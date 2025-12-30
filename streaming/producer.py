import json
import os
import pandas as pd
from kafka import KafkaProducer

BOOTSTRAP_SERVERS = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
INPUT_TOPIC = os.environ.get("KAFKA_INPUT_TOPIC", "transactions")
DATA_PATH = os.environ.get("DATA_PATH", "input/test.csv")

def main() -> None:
    df = pd.read_csv(DATA_PATH)
    df = df.reset_index(drop=True)

    producer = KafkaProducer(
        bootstrap_servers=BOOTSTRAP_SERVERS,
        value_serializer=lambda m: json.dumps(m).encode("utf-8"),
    )

    for idx, row in df.iterrows():
        record = row.to_dict()
        record["transaction_id"] = int(idx)

        producer.send(INPUT_TOPIC, value=record)

    producer.flush()

if __name__ == "__main__":
    main()
