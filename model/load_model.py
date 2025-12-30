import joblib
import logging
from pathlib import Path
from typing import Any


def load_model(model_path: str | Path) -> Any:
    try:
        return joblib.load(model_path)
    except Exception as exc:
        logging.exception("Failed to load model from %s: %s", model_path, exc)
        raise
