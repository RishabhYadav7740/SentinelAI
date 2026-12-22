import joblib
from backend.config import MODELS
from ml.train import features


def predict(frame):
    model = joblib.load(MODELS / "anomaly_model.joblib")
    result = frame.sort_values("timestamp").copy()
    result["anomaly"] = model.predict(features(result)) == -1
    return result
