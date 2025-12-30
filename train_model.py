from pathlib import Path

import joblib
import pandas as pd
from catboost import CatBoostClassifier, Pool
from sklearn.metrics import (
    roc_auc_score,
    average_precision_score,
    log_loss,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split

from scripts.preprocess import preprocess  # тот же препроцесс, что в Docker


DATA_PATH = Path("data/train.csv")
MODEL_PATH = Path("model/model.pkl")


def main():
    df = pd.read_csv(DATA_PATH)

    y = df["target"]
    X_raw = df.drop(columns=["target"])

    X = preprocess(X_raw)

    num_cols = X.select_dtypes(include="number").columns.tolist()
    cat_cols = X.select_dtypes(exclude="number").columns.tolist()

    print("Numeric features:", num_cols)
    print("Categorical features:", cat_cols)

    X_train, X_val, y_train, y_val = train_test_split(
        X,
        y,
        test_size=0.10,
        random_state=42,
        stratify=y,
    )

    train_pool = Pool(X_train, y_train, cat_features=cat_cols)
    val_pool = Pool(X_val, y_val, cat_features=cat_cols)

    model = CatBoostClassifier(
        iterations=300,
        depth=6,
        learning_rate=0.1,
        loss_function="Logloss",
        eval_metric="AUC",
        random_seed=42,
        verbose=50,
        thread_count=-1,
    )

    model.fit(train_pool, eval_set=val_pool, use_best_model=True)

    val_proba = model.predict_proba(val_pool)[:, 1]
    val_pred = (val_proba >= 0.5).astype(int)

    print("\n=== Validation metrics (CatBoost) ===")
    print(f"ROC-AUC:   {roc_auc_score(y_val, val_proba):.4f}")
    print(f"PR-AUC:    {average_precision_score(y_val, val_proba):.4f}")
    print(f"LogLoss:   {log_loss(y_val, val_proba):.4f}")
    print(f"Accuracy:  {(val_pred == y_val).mean():.4f}")
    print(f"Precision: {precision_score(y_val, val_pred):.4f}")
    print(f"Recall:    {recall_score(y_val, val_pred):.4f}")
    print(f"F1:        {f1_score(y_val, val_pred):.4f}")

    importances = model.get_feature_importance(train_pool)
    print("\nTop 10 features by importance:")
    for name, score in sorted(zip(X.columns, importances), key=lambda x: x[1], reverse=True)[:10]:
        print(f"{name:25s} {score:.4f}")

    MODEL_PATH.parent.mkdir(exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    print(f"\nSaved CatBoost model to {MODEL_PATH}")


if __name__ == "__main__":
    main()
