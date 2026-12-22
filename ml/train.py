import json
import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    average_precision_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from backend.config import DATA, MODELS

NUMERIC = ["amount", "response_time", "failure_rate", "error_rate", "hour"]
CATEGORICAL = ["gateway"]


def features(frame):
    frame = frame.sort_values("timestamp").copy()
    frame["timestamp"] = pd.to_datetime(frame.timestamp)
    frame["failure_rate"] = (
        (frame.status == "failed").astype(float).rolling(30, min_periods=1).mean()
    )
    frame["error_rate"] = (
        (~frame.error_code.isin(["NONE", "DECLINED"]))
        .astype(float)
        .rolling(30, min_periods=1)
        .mean()
    )
    frame["hour"] = frame.timestamp.dt.hour
    return frame[NUMERIC + CATEGORICAL]


def train():
    frame = pd.read_csv(DATA / "transactions.csv")
    x = features(frame)
    split = int(len(frame) * 0.45)
    preprocessor = ColumnTransformer(
        [
            ("numeric", "passthrough", NUMERIC),
            ("category", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL),
        ]
    )
    model = Pipeline(
        [
            ("preprocessing", preprocessor),
            ("isolation", IsolationForest(n_estimators=100, contamination=0.05, random_state=42)),
        ]
    )
    model.fit(x.iloc[:split][frame.anomaly_label.iloc[:split] == 0])
    y = frame.anomaly_label.iloc[split:]
    pred = (model.predict(x.iloc[split:]) == -1).astype(int)
    metrics = dict(
        precision=precision_score(y, pred, zero_division=0),
        recall=recall_score(y, pred, zero_division=0),
        f1=f1_score(y, pred, zero_division=0),
        confusion_matrix=confusion_matrix(y, pred, labels=[0, 1]).tolist(),
        pr_auc=average_precision_score(y, -model.decision_function(x.iloc[split:])),
        test_records=len(y),
    )
    joblib.dump(model, MODELS / "anomaly_model.joblib")
    (MODELS / "metrics.json").write_text(json.dumps(metrics, indent=2))
    return metrics


if __name__ == "__main__":
    print(train())
