import json
import logging
import numpy as np
from typing import Sequence, Any


def save_top_feature_importances(model: Any, feature_names: Sequence[str], output_path: str) -> dict:
    try:
        classifier = model.named_steps['classifier']
        coefs = np.abs(classifier.coef_[0])
    except Exception as exc:
        logging.warning('Could not compute feature importances: %s', exc)
        return {}
    paired = list(zip(feature_names, coefs))
    paired.sort(key=lambda x: x[1], reverse=True)
    top5 = paired[:5]
    top_dict = {name: float(value) for name, value in top5}
    try:
        with open(output_path, 'w') as f:
            json.dump(top_dict, f, indent=2)
    except Exception as exc:
        logging.warning('Failed to write feature importances JSON: %s', exc)
    return top_dict
