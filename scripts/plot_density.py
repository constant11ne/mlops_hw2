import logging
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np


def plot_score_density(scores: np.ndarray, output_path: str) -> None:
    try:
        plt.figure()
        pd.Series(scores).plot(kind='kde')
        plt.title('Density of Fraud Scores')
        plt.xlabel('Fraud Score')
        plt.ylabel('Density')
        plt.tight_layout()
        plt.savefig(output_path)
        plt.close()
    except Exception as exc:
        logging.warning('Failed to generate density plot: %s', exc)
