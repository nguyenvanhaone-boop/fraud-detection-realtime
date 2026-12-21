import asyncio
import logging
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path

import psycopg
from fastapi import FastAPI, HTTPException, Query, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from starlette.concurrency import run_in_threadpool

from .database import Database, InvalidAssignee, PayloadConflict, ReviewConflict, TransactionMissing
from .schemas import FeedbackIn, LoginIn, TransactionIn, TransactionOut
from .auth import AuthStore, COOKIE, SESSION_SECONDS
from .scoring import ScoringService
from .latency import IngestLatency
from .graph import SIMULATED_GRAPH_NOTICE, TransactionGraph
from .monitoring import ApiMetrics

logger = logging.getLogger("uvicorn.error")
ROOT = Path(__file__).resolve().parents[2]


def create_app(database=None, config_dir=None):
    @asynccontextmanager
    async def lifespan(app):
        app.state.scoring = ScoringService(config_dir or ROOT / "ml/config")
        app.state.ingest_latency = IngestLatency()
        app.state.db = database or Database({
            "host": os.environ.get("PGHOST", "127.0.0.1"),
            "port": os.environ.get("PGPORT", "5432"),
            "dbname": os.environ.get("PGDATABASE", "fraud"),
            "user": os.environ.get("PGUSER", "fraud"),
            "password": os.environ["PGPASSWORD"],
        })
        app.state.db.migrate()
        app.state.auth = AuthStore(app.state.db)
        app.state.graph = TransactionGraph()
        try:
            records = app.state.db.list(limit=500, offset=0)
            app.state.graph.build_from_records(records)
        except Exception as exc:
            logger.warning("Graph pre-population skipped: %s", exc)
        app.state.monitoring.attach(app.state.scoring, app.state.ingest_latency)
        yield

    app = FastAPI(title="Fraud API - simulated banking demo", version="0.2.0", lifespan=lifespan)
    app.state.monitoring = ApiMetrics(app.router.routes)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        if request.url.path == "/api/auth/login":
            # Pydantic errors include input values; never echo login credentials.
            return JSONResponse(status_code=422, content={"detail": "Invalid login input"})
        return await request_validation_exception_handler(request, exc)
    origins = [origin.strip() for origin in os.environ.get(
        "WEB_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000,http://localhost:3100,http://127.0.0.1:3100,http://localhost:5173,http://127.0.0.1:5173"
    ).split(",") if origin.strip()]

    @app.post("/api/auth/login")
    def login(credentials: LoginIn, request: Request, response: Response):
        address = request.client.host if request.client else "unknown"
        if not app.state.auth.allowed_attempt(credentials.username, address):
            raise HTTPException(429, "Too many login attempts; retry after 15 minutes")
        result = app.state.auth.login(credentials.username, credentials.password)
        if result is None:
            raise HTTPException(401, "Invalid username or password")
        token, user = result
        app.state.auth.logout(request.cookies.get(COOKIE))
        response.set_cookie(COOKIE, token, max_age=SESSION_SECONDS, httponly=True,
                            secure=os.environ.get("COOKIE_SECURE", "false").lower() == "true", samesite="strict", path="/")
        return user

    @app.get("/api/auth/me")
    def me(request: Request):
        return request.state.user

    @app.post("/api/auth/logout")
    def logout(request: Request, response: Response):
        app.state.auth.logout(request.cookies.get(COOKIE))
        response.delete_cookie(COOKIE, path="/")
        return {"status": "logged_out"}

    @app.exception_handler(ReviewConflict)
    async def review_conflict(request, exc):
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @app.exception_handler(TransactionMissing)
    async def missing_transaction(request, exc):
        return JSONResponse(status_code=404, content={"detail": "Transaction not found"})

    @app.exception_handler(InvalidAssignee)
    async def invalid_assignee(request, exc):
        return JSONResponse(status_code=422, content={"detail": str(exc)})

    @app.get("/api/transactions/{transaction_id}/feedback")
    def feedback(transaction_id: str):
        return app.state.db.feedback(transaction_id)

    @app.put("/api/transactions/{transaction_id}/feedback")
    def save_feedback(transaction_id: str, update: FeedbackIn, request: Request):
        payload = {**update.model_dump(mode="json"), "actor": request.state.user["username"], "actor_verified": True}
        return app.state.db.save_feedback(transaction_id, payload)

    @app.get("/api/audit")
    def audit(transaction_id: str | None = Query(None, min_length=1, max_length=64),
              limit: int = Query(50, ge=1, le=100),
              before_id: int | None = Query(None, ge=1, le=9223372036854775807)):
        return app.state.db.audit(transaction_id, limit, before_id)

    @app.get("/api/dashboard")
    def dashboard():
        return app.state.db.dashboard()

    @app.get("/api/metrics")
    def metrics():
        return {**app.state.scoring.metrics(), "latency": app.state.ingest_latency.snapshot()}

    @app.get("/api/alerts")
    def alerts(limit: int = Query(100, ge=1, le=100), offset: int = Query(0, ge=0, le=10000)):
        return {"policy": app.state.scoring.policy.describe(),
                "items": app.state.db.alerts(limit, offset)}

    @app.get("/api/alerts/{transaction_id}", response_model=TransactionOut)
    def alert_detail(transaction_id: str):
        row = app.state.db.get(transaction_id)
        if row is None or row["score_result"].get("decision") not in {"REVIEW", "BLOCK_SIMULATED"}:
            raise HTTPException(404, "Alert not found")
        return app.state.db.response(row)

    @app.get("/api/review-candidates")
    def review_candidates(limit: int = Query(100, ge=1, le=100)):
        return {
            "mode": "lightgbm_review_candidates" if app.state.scoring.mode == "lightgbm" else "baseline_review_candidates",
            "operational_threshold": None,
            "model_sha256": app.state.scoring.model_hash,
            "score_semantics": "uncalibrated_ranking_score",
            "items": app.state.db.review_candidates(app.state.scoring.model_hash, limit),
        }

    @app.websocket("/ws/events")
    async def events(socket: WebSocket):
        if socket.headers.get("origin") and socket.headers["origin"] not in origins:
            await socket.close(code=1008)
            return
        await socket.accept()
        try:
            while True:
                user = await run_in_threadpool(app.state.auth.user, socket.cookies.get(COOKIE))
                if not user:
                    await socket.close(code=1008, reason="Login required")
                    return
                snapshot = await run_in_threadpool(app.state.db.dashboard)
                await socket.send_json({"type": "transactions.snapshot", "data": snapshot})
                # Bounded snapshots also resync after reconnect and across API workers.
                try:
                    message = await asyncio.wait_for(socket.receive(), timeout=2)
                    if message["type"] == "websocket.receive":
                        # The endpoint is server-push only; reject text and binary frames consistently.
                        await socket.close(code=1003, reason="Client data is not supported")
                    return
                except asyncio.TimeoutError:
                    pass
        except WebSocketDisconnect:
            pass
        except psycopg.Error:
            await socket.close(code=1013, reason="Database unavailable")

    async def access_guard(request: Request):
        """Return a rejection response, or None when the request may proceed."""
        if request.url.path.startswith("/api/") and request.method != "OPTIONS":
            if request.method not in ("GET", "HEAD"):
                if request.headers.get("x-requested-with") != "FraudShield" or (
                    request.headers.get("origin") and request.headers["origin"] not in origins
                ):
                    return JSONResponse(status_code=403, content={"detail": "Untrusted write request"}, headers={"Cache-Control": "no-store"})
            if request.url.path != "/api/auth/login":
                user = await run_in_threadpool(app.state.auth.user, request.cookies.get(COOKIE))
                if not user:
                    return JSONResponse(status_code=401, content={"detail": "Login required"}, headers={"Cache-Control": "no-store"})
                request.state.user = user
                if request.method not in ("GET", "HEAD") and request.url.path != "/api/auth/logout" and user["role"] != "analyst":
                    return JSONResponse(status_code=403, content={"detail": "Analyst role required"}, headers={"Cache-Control": "no-store"})
        return None

    @app.middleware("http")
    async def request_log(request: Request, call_next):
        started = time.perf_counter()
        try:
            # Rejections fall through to the shared metrics/log path below.
            response = await access_guard(request) or await call_next(request)
        except psycopg.Error:
            response = JSONResponse(status_code=503, content={"detail": "Database unavailable"})
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        elapsed = time.perf_counter() - started
        if request.method == "POST" and request.url.path == "/api/transactions" and response.status_code == 201:
            app.state.ingest_latency.observe(elapsed * 1000)
            app.state.monitoring.ingest_seconds.observe(elapsed)
        app.state.monitoring.observe_request(request.scope, request.method, response.status_code, elapsed)
        logger.info("method=%s status=%s latency_ms=%.2f", request.method, response.status_code,
                    (time.perf_counter() - started) * 1000)
        return response

    @app.exception_handler(psycopg.Error)
    async def database_unavailable(request, exc):
        logger.error("database_error=%s", type(exc).__name__)
        return JSONResponse(status_code=503, content={"detail": "Database unavailable"})

    @app.exception_handler(PayloadConflict)
    async def conflict(request, exc):
        return JSONResponse(status_code=409, content={"detail": "transaction_id already exists with different payload"})

    @app.get("/metrics", include_in_schema=False)
    def prometheus_metrics():
        # Unauthenticated aggregate counters for Prometheus (DEC-024); no IDs or payloads.
        body, content_type = app.state.monitoring.render()
        return Response(body, media_type=content_type, headers={"Cache-Control": "no-store"})

    @app.get("/health/live")
    def live():
        return {"status": "ok"}

    @app.get("/health/ready")
    def ready():
        app.state.db.ready()
        return {"status": "ready", "model_version": app.state.scoring.artifact["version"]}

    @app.post("/api/transactions", response_model=TransactionOut, status_code=201)
    def ingest(transaction: TransactionIn, response: Response):
        payload = transaction.canonical()
        previous = app.state.db.get(transaction.transaction_id)
        if previous:
            if previous["payload"] != payload:
                raise PayloadConflict
            response.status_code = 200
            app.state.monitoring.replayed.inc()
            return app.state.db.response(previous)
        scored = app.state.scoring.score(transaction)
        result, created = app.state.db.save(payload, scored)
        if created:
            try:
                app.state.graph.add_transaction(payload, scored)
            except Exception as exc:
                logger.warning("Graph update skipped for %s: %s", transaction.transaction_id, exc)
        response.status_code = 201 if created else 200
        if created:
            app.state.monitoring.observe_scored(result.get("decision"), app.state.scoring.mode)
        else:
            app.state.monitoring.replayed.inc()
        return result

    @app.get("/api/graph/subgraph")
    def graph_subgraph(
        account_id: str | None = Query(None, max_length=80),
        transaction_id: str | None = Query(None, max_length=64),
        depth: int = Query(2, ge=1, le=5),
        limit: int = Query(60, ge=1, le=200),
    ):
        return app.state.graph.bfs_subgraph(
            start_account_id=account_id,
            start_tx_id=transaction_id,
            max_depth=depth,
            limit=limit,
        )

    @app.get("/api/graph/cycles")
    def graph_cycles(max_length: int = Query(5, ge=3, le=8)):
        cycles = app.state.graph.detect_cycles(max_length=max_length)
        return {
            "total_cycles": len(cycles),
            "cycles": cycles,
            "simulated_data": True,
            "affects_risk_score": False,
            "data_notice": SIMULATED_GRAPH_NOTICE,
        }

    @app.get("/api/graph/stats")
    def graph_stats():
        return app.state.graph.get_stats()

    @app.get("/api/graph/accounts/{account_id}/features")
    def graph_account_features(account_id: str):
        return app.state.graph.extract_node_features(account_id)

    @app.post("/api/graph/sync")
    def graph_sync():
        rows = app.state.db.list(limit=1000, offset=0)
        app.state.graph.build_from_records(rows)
        return {"status": "synced", "stats": app.state.graph.get_stats()}

    @app.get("/api/transactions", response_model=list[TransactionOut])
    def list_transactions(limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0, le=10000)):
        return app.state.db.list(limit, offset)

    @app.get("/api/transactions/{transaction_id}", response_model=TransactionOut)
    def get_transaction(transaction_id: str):
        row = app.state.db.get(transaction_id)
        if row is None:
            raise HTTPException(404, "Transaction not found")
        return app.state.db.response(row)

    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True,
                       allow_methods=["GET", "POST", "PUT"], allow_headers=["Content-Type", "X-Requested-With"])
    return app


app = create_app()
