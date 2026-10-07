import hashlib
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb


class PayloadConflict(Exception):
    pass


class ReviewConflict(Exception):
    pass


class TransactionMissing(Exception):
    pass


class InvalidAssignee(Exception):
    pass


class Database:
    def __init__(self, options: dict):
        self.options = options

    def connect(self):
        return psycopg.connect(
            **self.options, row_factory=dict_row, connect_timeout=5,
            options="-c statement_timeout=10000 -c lock_timeout=10000",
        )

    def migrate(self):
        migrations = sorted((Path(__file__).resolve().parents[1] / "migrations").glob("[0-9]*_*.sql"))
        with self.connect() as conn:
            # Serialize migration startup across API processes.
            conn.execute("SELECT pg_advisory_xact_lock(140001)")
            conn.execute("""CREATE TABLE IF NOT EXISTS schema_migrations (
                version integer PRIMARY KEY, checksum text NOT NULL,
                applied_at timestamptz NOT NULL DEFAULT now())""")
            for migration in migrations:
                version = int(migration.name.split("_", 1)[0])
                sql = migration.read_text()
                checksum = hashlib.sha256(sql.encode()).hexdigest()
                previous = conn.execute("SELECT checksum FROM schema_migrations WHERE version = %s", (version,)).fetchone()
                if previous:
                    if previous["checksum"] != checksum:
                        raise RuntimeError(f"Migration {version:03} checksum changed; add a new migration")
                    continue
                conn.execute(sql)
                conn.execute("INSERT INTO schema_migrations (version, checksum) VALUES (%s, %s)", (version, checksum))

    def ready(self):
        with self.connect() as conn:
            conn.execute("SELECT transaction_id FROM transactions LIMIT 1")

    @staticmethod
    def response(row):
        score_result = dict(row["score_result"])
        score_result.setdefault("risk_score", round(float(score_result["model_score"]) * 100, 2))
        score_result.setdefault("reason_codes", [])
        score_result.setdefault("explanation_method", None)
        score_result.setdefault("explanation", None)
        score_result.setdefault("artifact_sha256", None)
        score_result.setdefault("decision_policy", None)
        return {
            "transaction": row["payload"],
            **score_result,
            "received_at": row["received_at"].isoformat(),
        }

    def get(self, transaction_id):
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM transactions WHERE transaction_id = %s", (transaction_id,)).fetchone()
            return row

    def save(self, payload, score):
        with self.connect() as conn:
            row = conn.execute(
                """INSERT INTO transactions (transaction_id, payload, score_result)
                   VALUES (%s, %s, %s) ON CONFLICT (transaction_id) DO NOTHING RETURNING *""",
                (payload["transaction_id"], Jsonb(payload), Jsonb(score)),
            ).fetchone()
            if row:
                return self.response(row), True
            # READ COMMITTED gets a fresh snapshot after a competing insert commits.
            row = conn.execute("SELECT * FROM transactions WHERE transaction_id = %s", (payload["transaction_id"],)).fetchone()
            if row["payload"] != payload:
                raise PayloadConflict
            return self.response(row), False

    def list(self, limit, offset):
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM transactions ORDER BY received_at DESC, transaction_id DESC LIMIT %s OFFSET %s",
                (limit, offset),
            ).fetchall()
            return [self.response(row) for row in rows]

    def dashboard(self):
        with self.connect() as conn:
            # Count and window must describe the same committed database snapshot.
            conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            total = conn.execute("SELECT count(*) AS total FROM transactions").fetchone()["total"]
            rows = conn.execute(
                "SELECT * FROM transactions ORDER BY received_at DESC, transaction_id DESC LIMIT 100"
            ).fetchall()
            return {"total": total, "transactions": [self.response(row) for row in rows]}

    def review_candidates(self, model_hash, limit=100):
        with self.connect() as conn:
            rows = conn.execute(
                """SELECT * FROM transactions
                   WHERE score_result->>'model_sha256' = %s
                   ORDER BY (score_result->>'model_score')::double precision DESC,
                            received_at DESC, transaction_id DESC LIMIT %s""",
                (model_hash, limit),
            ).fetchall()
            return [self.response(row) for row in rows]

    def alerts(self, limit=100, offset=0):
        with self.connect() as conn:
            rows = conn.execute(
                """SELECT * FROM transactions
                   WHERE score_result->>'decision' IN ('REVIEW', 'BLOCK_SIMULATED')
                   ORDER BY received_at DESC, transaction_id DESC LIMIT %s OFFSET %s""",
                (limit, offset),
            ).fetchall()
            return [self.response(row) for row in rows]

    @staticmethod
    def feedback_response(transaction_id, row):
        if row is None:
            return {"transaction_id": transaction_id, "version": 0, "status": "NEW",
                    "assigned_to": None, "conclusion": None, "note": "", "updated_at": None}
        return {"transaction_id": transaction_id, "version": row["version"],
                **row["state"], "updated_at": row["updated_at"].isoformat()}

    def feedback(self, transaction_id):
        with self.connect() as conn:
            if not conn.execute("SELECT 1 FROM transactions WHERE transaction_id = %s", (transaction_id,)).fetchone():
                raise TransactionMissing
            row = conn.execute("SELECT * FROM analyst_feedback WHERE transaction_id = %s", (transaction_id,)).fetchone()
            return self.feedback_response(transaction_id, row)

    def save_feedback(self, transaction_id, payload):
        with self.connect() as conn:
            # Lock the parent even for the first review, when no feedback row exists yet.
            if not conn.execute("SELECT 1 FROM transactions WHERE transaction_id = %s FOR UPDATE", (transaction_id,)).fetchone():
                raise TransactionMissing
            replay = conn.execute("SELECT * FROM audit_logs WHERE transaction_id = %s AND request_id = %s",
                                  (transaction_id, payload["request_id"])).fetchone()
            if replay:
                if replay["request_payload"] != payload:
                    raise ReviewConflict("request_id already used for a different update")
                return replay["after_state"]
            if payload["assigned_to"] is not None:
                assignee = conn.execute(
                    "SELECT 1 FROM app_users WHERE username = %s AND role = 'analyst' AND active",
                    (payload["assigned_to"],),
                ).fetchone()
                if not assignee:
                    raise InvalidAssignee("Assignee must be an active analyst username")
            previous = conn.execute("SELECT * FROM analyst_feedback WHERE transaction_id = %s", (transaction_id,)).fetchone()
            before = self.feedback_response(transaction_id, previous)
            if before["version"] != payload["expected_version"]:
                raise ReviewConflict("Review changed; reload the latest version before saving")
            state = {key: payload[key] for key in ("status", "assigned_to", "conclusion", "note")}
            row = conn.execute(
                """INSERT INTO analyst_feedback (transaction_id, version, state) VALUES (%s, %s, %s)
                   ON CONFLICT (transaction_id) DO UPDATE SET version = EXCLUDED.version,
                   state = EXCLUDED.state, updated_at = clock_timestamp() RETURNING *""",
                (transaction_id, before["version"] + 1, Jsonb(state)),
            ).fetchone()
            after = self.feedback_response(transaction_id, row)
            self.insert_audit(conn, transaction_id, payload, before, after)
            return after

    @staticmethod
    def insert_audit(conn, transaction_id, payload, before, after):
        conn.execute(
            """INSERT INTO audit_logs (transaction_id, request_id, actor, actor_verified, request_payload, before_state, after_state)
               VALUES (%s, %s, %s, %s, %s, %s, %s)""",
            (transaction_id, payload["request_id"], payload["actor"], payload.get("actor_verified", False), Jsonb(payload), Jsonb(before), Jsonb(after)),
        )

    def audit(self, transaction_id, limit, before_id):
        with self.connect() as conn:
            rows = conn.execute(
                """SELECT id, transaction_id, actor, actor_verified, before_state, after_state, created_at FROM audit_logs
                   WHERE (%s::text IS NULL OR transaction_id = %s)
                     AND (%s::bigint IS NULL OR id < %s)
                   ORDER BY id DESC LIMIT %s""", (transaction_id, transaction_id, before_id, before_id, limit),
            ).fetchall()
            return [{**row, "id": str(row["id"]), "created_at": row["created_at"].isoformat()} for row in rows]
