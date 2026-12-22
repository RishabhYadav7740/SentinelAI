import re
import json
import sqlite3
from datetime import datetime
import pandas as pd
from backend.config import DATA
from backend.database import DB
from ml.predict import predict


def date_from_question(question):
    iso = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", question)
    if iso:
        return pd.Timestamp(iso.group(1)).date().isoformat()
    match = re.search(
        r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2})(?:,?\s+(\d{4}))?",
        question,
        re.I,
    )
    if match:
        month = datetime.strptime(match.group(1).title(), "%B").month
        year = int(match.group(3) or (2026 if month == 1 else 2025))
        return datetime(year, month, int(match.group(2))).date().isoformat()
    return None


def collect(question):
    date = date_from_question(question)
    with sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True) as connection:
        transactions = predict(
            pd.read_sql_query("SELECT * FROM transactions ORDER BY timestamp", connection)
        )
        if date:
            logs = pd.read_sql_query(
                "SELECT * FROM system_logs WHERE substr(timestamp,1,10)=? ORDER BY timestamp",
                connection,
                params=(date,),
            )
        else:
            logs = pd.read_sql_query("SELECT * FROM system_logs ORDER BY timestamp", connection)
    if date:
        transactions = transactions[transactions.timestamp.str.startswith(date)]
    failures = transactions[transactions.status == "failed"]
    errors = failures[~failures.error_code.isin(["NONE", "DECLINED"])].error_code.value_counts()
    log_errors = logs[logs.level == "ERROR"].error_code.value_counts()
    historical = json.loads((DATA / "historical_incidents.json").read_text())
    historical = [
        incident for incident in historical if incident["supporting_evidence"] in errors.index
    ][:6]
    return dict(
        date=date,
        records=len(transactions),
        failures=len(failures),
        failure_rate=round(len(failures) / max(1, len(transactions)), 4),
        anomalies=int(transactions.anomaly.sum()),
        errors={str(k): int(v) for k, v in errors.items()},
        log_errors={str(k): int(v) for k, v in log_errors.items()},
        sample_logs=logs[logs.error_code.isin(errors.index)].head(15).to_dict("records"),
        historical_incidents=historical,
        gateway_rates=transactions.groupby("gateway")
        .status.apply(lambda s: round(float((s == "failed").mean()), 4))
        .to_dict(),
    )
