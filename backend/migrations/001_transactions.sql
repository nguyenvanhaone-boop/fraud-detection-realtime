CREATE TABLE IF NOT EXISTS transactions (
    transaction_id varchar(64) PRIMARY KEY,
    payload jsonb NOT NULL,
    score_result jsonb NOT NULL,
    received_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX IF NOT EXISTS transactions_received_idx
    ON transactions (received_at DESC, transaction_id DESC);
