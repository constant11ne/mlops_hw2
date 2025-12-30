import pandas as pd
import numpy as np
from typing import Iterable


def save_submission(preds: np.ndarray, sample_ids: Iterable, output_path: str) -> None:
    assert len(preds) == len(sample_ids), "Number of predictions must match number of sample IDs"
    df = pd.DataFrame({
        'index': sample_ids,
        'prediction': preds
    })
    df.to_csv(output_path, index=False)
