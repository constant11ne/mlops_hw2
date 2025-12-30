import pandas as pd
import numpy as np
from typing import Any


def generate_scores(features: pd.DataFrame, model: Any) -> np.ndarray:
    probabilities = model.predict_proba(features)[:, 1]
    return probabilities
