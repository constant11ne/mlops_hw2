import json
import os
import pandas as pd
from kafka import KafkaConsumer, KafkaProducer
from joblib import load

# импортируем ваш препроцессинг из ДЗ3
from scripts.preprocess import preprocess

BOOTSTRAP_SERVERS = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
INPUT_TOPIC = os.environ.get("KAFKA_INPUT_TOPIC", "transactions")
OUTPUT_TOPIC = os.environ.get("KAFKA_OUTPUT_TOPIC", "scores")
MODEL_PATH = os.environ.get("MODEL_PATH", "model/model.pkl")
THRESHOLD = float(os.environ.get("FRAUD_THRESHOLD", "0.5"))

def main() -> None:
    consumer = KafkaConsumer(
        INPUT_TOPIC,
        bootstrap_servers=BOOTSTRAP_SERVERS,
        value_deserializer=lambda m: json.loads(m.decode("utf-8")),
        auto_offset_reset="earliest",
        enable_auto_commit=True,
    )
    producer = KafkaProducer(
        bootstrap_servers=BOOTSTRAP_SERVERS,
        value_serializer=lambda m: json.dumps(m).encode("utf-8"),
    )

    model = load(MODEL_PATH)

    for message in consumer:
        record = message.value
        df = pd.DataFrame([record])
        features = preprocess(df)
        proba = model.predict_proba(features)[:, 1]
        score = float(proba[0])
        fraud_flag = int(score >= THRESHOLD)
        out = {
            "transaction_id": record.get("transaction_id"),
            "score": score,
            "fraud_flag": fraud_flag,
        }
        producer.send(OUTPUT_TOPIC, value=out)
        producer.flush()

if __name__ == "__main__":
    main()
