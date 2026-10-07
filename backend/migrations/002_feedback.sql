CREATE TABLE analyst_feedback (
    transaction_id varchar(64) PRIMARY KEY REFERENCES transactions(transaction_id),
    version integer NOT NULL CHECK (version > 0),
    state jsonb NOT NULL,
    updated_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE audit_logs (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    transaction_id varchar(64) NOT NULL REFERENCES transactions(transaction_id),
    request_id uuid NOT NULL,
    actor varchar(80) NOT NULL,
    request_payload jsonb NOT NULL,
    before_state jsonb NOT NULL,
    after_state jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (transaction_id, request_id)
);
CREATE INDEX audit_logs_transaction_idx ON audit_logs (transaction_id, id DESC);
