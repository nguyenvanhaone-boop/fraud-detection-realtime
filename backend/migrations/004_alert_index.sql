CREATE INDEX transactions_alert_received_idx
ON transactions (received_at DESC, transaction_id DESC)
WHERE score_result->>'decision' IN ('REVIEW', 'BLOCK_SIMULATED');
