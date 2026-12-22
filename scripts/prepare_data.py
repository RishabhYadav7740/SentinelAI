"""Generate coherent fictional payment incidents with a fixed seed."""

import json
import random
import csv
from datetime import datetime, timedelta
from backend.config import DATA

SCENARIOS = [
    (
        "Gateway timeout",
        "GATEWAY_TIMEOUT",
        "gateway-a",
        "payments",
        "Check gateway health, increase backoff, and route to a healthy gateway.",
    ),
    (
        "Database connection failure",
        "DB_CONNECTION",
        "gateway-b",
        "database",
        "Inspect connection pool and restore database connectivity.",
    ),
    (
        "Server overload",
        "SERVER_OVERLOAD",
        "gateway-a",
        "payments",
        "Inspect CPU saturation and scale capacity after verifying load.",
    ),
    (
        "Incorrect payment configuration",
        "CONFIG_INVALID",
        "gateway-c",
        "configuration",
        "Review recent configuration changes and validate credentials.",
    ),
    (
        "External API failure",
        "EXTERNAL_API",
        "gateway-b",
        "external-api",
        "Check supplier status and activate circuit breaker.",
    ),
    (
        "Network connectivity issue",
        "NETWORK_ERROR",
        "gateway-c",
        "network",
        "Check DNS, routing, and packet loss.",
    ),
]


def generate():
    rng = random.Random(42)
    dates = [datetime(2025, 12, 1) + timedelta(minutes=4 * i) for i in range(10000)]
    rows, logs = [], []
    incidents, evaluation = [], []
    windows = {5: 0, 9: 1, 15: 0, 17: 2, 19: 3, 21: 4, 23: 5, 25: 1}
    for i, timestamp in enumerate(dates):
        gateway = rng.choice(["gateway-a", "gateway-b", "gateway-c"])
        code = "NONE"
        scenario = windows.get(timestamp.day)
        abnormal = (
            scenario is not None and 9 <= timestamp.hour < 17 and gateway == SCENARIOS[scenario][2]
        )
        if abnormal and rng.random() < 0.72:
            cause, code, gateway, service, _ = SCENARIOS[scenario]
            response = rng.uniform(1800, 8000)
        else:
            service = "payments"
            response = rng.lognormvariate(5.4, 0.35)
            if rng.random() < 0.025:
                code = "DECLINED"
        status = "failed" if code != "NONE" else "success"
        rows.append(
            [
                f"T{i:05}",
                timestamp,
                round(rng.lognormvariate(5, 1), 2),
                rng.choice(["card", "upi", "wallet"]),
                gateway,
                status,
                round(response, 2),
                code,
                service,
                int(abnormal),
            ]
        )
        if i % 3 == 0 or code not in ("NONE", "DECLINED"):
            logs.append(
                [
                    f"L{len(logs):05}",
                    timestamp,
                    service,
                    "ERROR" if code != "NONE" else "INFO",
                    code,
                    f"{gateway}: {code.replace('_', ' ').lower()}",
                    round(response, 2),
                ]
            )
    columns = [
        "transaction_id",
        "timestamp",
        "amount",
        "payment_method",
        "gateway",
        "status",
        "response_time",
        "error_code",
        "service_id",
        "anomaly_label",
    ]
    with (DATA / "transactions.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(columns)
        writer.writerows(rows)
    with (DATA / "system_logs.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            ["log_id", "timestamp", "service_id", "level", "error_code", "message", "response_time"]
        )
        writer.writerows(logs)
    docs = DATA / "documents"
    docs.mkdir(exist_ok=True)
    for cause, code, gateway, service, resolution in SCENARIOS:
        (docs / f"{code.lower()}.txt").write_text(
            f"SentinelAI synthetic troubleshooting guide: {cause}.\nError code {code} indicates a possible {cause.lower()}. Correlate error logs, failure spikes and latency before attributing cause. Service {service}; affected gateway may be {gateway}. {resolution} Escalate if evidence is incomplete.",
            encoding="utf-8",
        )
    for i in range(24):
        cause, code, gateway, service, resolution = SCENARIOS[i % 6]
        incidents.append(
            dict(
                incident_id=f"H{i:03}",
                incident_date=f"2025-11-{i+1:02}",
                description=f"Fictional prior {cause.lower()}",
                affected_service=service,
                root_cause=cause,
                supporting_evidence=code,
                resolution=resolution,
            )
        )
    for day, index in windows.items():
        cause, code, gateway, service, resolution = SCENARIOS[index]
        for phrasing in (
            "Why did failures increase",
            "Investigate latency and failure errors",
            "What caused payment problems",
        ):
            evaluation.append(
                dict(
                    question=f"{phrasing} on December {day}?",
                    date=f"2025-12-{day:02}",
                    expected_code=code,
                    expected_document=f"{code.lower()}.txt",
                )
            )
    evaluation.extend(
        [
            dict(
                question="What caused failures on December 2?",
                date="2025-12-02",
                expected_code=None,
            ),
            dict(question="What happened on January 1?", date="2026-01-01", expected_code=None),
        ]
    )
    (DATA / "historical_incidents.json").write_text(json.dumps(incidents, indent=2))
    (DATA / "evaluation").mkdir(exist_ok=True)
    (DATA / "evaluation" / "scenarios.json").write_text(json.dumps(evaluation, indent=2))


if __name__ == "__main__":
    generate()
