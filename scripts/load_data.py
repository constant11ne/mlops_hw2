from pathlib import Path
import logging
import pandas as pd
from typing import Any


def load_data(input_path: str | Path) -> pd.DataFrame:
    try:
        return pd.read_csv(input_path)
    except Exception as exc:
        logging.exception("Failed to read input file %s: %s", input_path, exc)
        raise
