import pandas as pd
from typing import Iterable


def preprocess(df: pd.DataFrame) -> pd.DataFrame:
    df_proc = df.copy()

    for id_col in ('transaction_id', 'index', 'id'):
        if id_col in df_proc.columns:
            df_proc = df_proc.drop(columns=id_col)

    for col in df_proc.columns:
        if pd.api.types.is_numeric_dtype(df_proc[col]):
            df_proc[col] = df_proc[col].fillna(0)
        else:
            df_proc[col] = df_proc[col].fillna('missing')

    return df_proc
