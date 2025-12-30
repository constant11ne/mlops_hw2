import json
import os
import psycopg2
from kafka import KafkaConsumer

BOOTSTRAP_SERVERS = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
SCORES_TOPIC = os.environ.get("KAFKA_SCORES_TOPIC", "scores")
POSTGRES_DSN = os.environ.get(
    "POSTGRES_DSN",
    "dbname=fraud user=fraud password=fraud host=postgres port=5432",
)

def main() -> None:
    conn = psycopg2.connect(POSTGRES_DSN)
    conn.autocommit = True
    cur = conn.cursor()

    consumer = KafkaConsumer(
        SCORES_TOPIC,
        bootstrap_servers=BOOTSTRAP_SERVERS,
        value_deserializer=lambda m: json.loads(m.decode("utf-8")),
        auto_offset_reset="earliest",
        enable_auto_commit=True,
    )

    for message in consumer:
        data = message.value

        tx_id = data.get("transaction_id")
        if tx_id is None or (isinstance(tx_id, str) and tx_id.strip() == ""):
            tx_id = message.offset


        cur.execute(
            "INSERT INTO fraud_scores (transaction_id, score, fraud_flag) VALUES (%s, %s, %s)",
            (
                tx_id,
                data.get("score"),
                bool(data.get("fraud_flag")),
            ),
        )

if __name__ == "__main__":
    main()
