CREATE TABLE IF NOT EXISTS fraud_scores (
    id SERIAL PRIMARY KEY,
    transaction_id VARCHAR(255),
    score DOUBLE PRECISION,
    fraud_flag BOOLEAN,
    created_at TIMESTAMPTZ DEFAULT now()
);
