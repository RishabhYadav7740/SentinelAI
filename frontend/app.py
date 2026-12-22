import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import json
import os
import uuid
import pandas as pd
import plotly.express as px
import streamlit as st
from backend.config import DATA, MODELS, STORAGE
from backend import services, database
from frontend import api_client
from ai import rag, llm
from ai.knowledge_graph import figure
from ml.predict import predict

st.set_page_config(page_title="SentinelAI", page_icon="🔎", layout="wide")


@st.cache_resource
def setup():
    services.bootstrap()
    return True


setup()
if "session" not in st.session_state:
    st.session_state.session = str(uuid.uuid4())
    st.session_state.messages = []
session = st.session_state.session
private = STORAGE / "sessions" / session
uploads = private / "uploads"
index = private / "index"
uploads.mkdir(parents=True, exist_ok=True)
if not (index / "documents.faiss").exists():
    rag.build_index(uploads, index)
st.sidebar.title("SentinelAI")
page = st.sidebar.radio(
    "Navigate",
    [
        "Home",
        "Dashboard",
        "AI Investigation",
        "AI Chat",
        "Knowledge Base",
        "History",
        "Model Evaluation",
    ],
    key="page",
)
st.sidebar.caption("Student demonstration · synthetic data")
st.sidebar.caption("Gemini configured" if llm.configured() else "Evidence-only mode")
if page == "Home":
    st.title("SentinelAI")
    st.subheader("Intelligent AI investigation and root cause analysis")
    st.write(
        "Explore correlated payment transactions, logs, historical incidents and technical evidence. Investigate failures, detect anomalies and generate evidence-supported findings."
    )
    st.markdown("**Evidence Agent → Investigation Agent → Verification Agent**")
    st.write("Python · Gemini · LangGraph · FAISS · Isolation Forest · SQLite · Streamlit")
    st.caption("Developed by Rishabh Yadav · Final-year B.Tech Data Science")
    st.button(
        "Start an investigation",
        type="primary",
        on_click=lambda: st.session_state.update(page="AI Investigation"),
    )
elif page == "Dashboard":
    st.title("Payment system dashboard")
    frame = predict(pd.read_csv(DATA / "transactions.csv"))
    frame["date"] = pd.to_datetime(frame.timestamp).dt.date
    dates = st.date_input("Date range", (frame.date.min(), frame.date.max()))
    if len(dates) == 2:
        frame = frame[frame.date.between(*dates)]
    gateways = st.multiselect(
        "Gateways", sorted(frame.gateway.unique()), default=sorted(frame.gateway.unique())
    )
    statuses = st.multiselect("Status", ["success", "failed"], default=["success", "failed"])
    frame = frame[frame.gateway.isin(gateways) & frame.status.isin(statuses)]
    if frame.empty:
        st.info("No matching transactions.")
        st.stop()
    cols = st.columns(6)
    for col, label, value in zip(
        cols,
        ["Transactions", "Successful", "Failed", "Success rate", "Anomalies", "Investigations"],
        [
            len(frame),
            int((frame.status == "success").sum()),
            int((frame.status == "failed").sum()),
            f"{(frame.status=='success').mean():.1%}",
            int(frame.anomaly.sum()),
            len(database.history(session)),
        ],
    ):
        col.metric(label, value)
    daily = (
        frame.assign(success=frame.status == "success")
        .groupby("date", as_index=False)
        .agg(
            success=("success", "mean"),
            response_time=("response_time", "mean"),
            anomalies=("anomaly", "sum"),
        )
    )
    a, b = st.columns(2)
    a.plotly_chart(px.line(daily, x="date", y="success", title="Daily success rate"))
    b.plotly_chart(px.pie(frame, names="status", title="Transaction outcomes"))
    a.plotly_chart(
        px.bar(
            frame.assign(failed=frame.status == "failed")
            .groupby("gateway", as_index=False)
            .failed.mean(),
            x="gateway",
            y="failed",
            title="Gateway failure rate",
        )
    )
    b.plotly_chart(
        px.bar(
            frame.error_code.value_counts().rename_axis("error").reset_index(name="count"),
            x="error",
            y="count",
            title="Error distribution",
        )
    )
    a.plotly_chart(px.line(daily, x="date", y="response_time", title="Response time"))
    b.plotly_chart(px.bar(daily, x="date", y="anomalies", title="Detected anomalies"))
elif page == "AI Investigation":
    st.title("Investigate a payment incident")
    question = st.text_area(
        "Investigation question",
        "Why did payment failures increase on December 15?",
        max_chars=1000,
    )
    if st.button("Run investigation", type="primary"):
        with st.spinner("Running evidence collection, investigation and verification..."):
            try:
                st.session_state.result = api_client.investigate(
                    question,
                    session,
                    str(index),
                    allow_llm=not bool(os.getenv("SENTINEL_READ_ONLY")),
                )
            except Exception as error:
                st.error(f"Investigation failed: {type(error).__name__}")
    state = st.session_state.get("result")
    if state:
        st.subheader(state["result"]["finding"])
        st.caption(state["result"]["mode"])
        for event in state["events"]:
            st.success(f"{event['agent']} · {event['seconds']} s · {event['details']}")
        evidence = state["evidence"]
        columns = st.columns(4)
        for col, label, value in zip(
            columns,
            ["Records inspected", "Failed payments", "Failure rate", "Anomalies"],
            [
                evidence["records"],
                evidence["failures"],
                f"{evidence['failure_rate']:.1%}",
                evidence["anomalies"],
            ],
        ):
            col.metric(label, value)
        st.subheader("Verified evidence")
        for cause in state["result"]["verified"]:
            with st.container(border=True):
                st.markdown(f"**{cause['cause']} · {cause['level']}**")
                st.write(
                    f"{cause['transaction_count']} matching failed transactions and {cause['log_count']} matching error logs."
                )
                st.caption("Evidence citations: " + ", ".join(cause["citations"]))
                if cause["contradictions"]:
                    st.write(cause["contradictions"])
        if not state["result"]["verified"]:
            st.info("No candidate met the evidence verification requirements.")
        if state["result"].get("ai_summary"):
            st.write(state["result"]["ai_summary"])
        with st.expander("Transaction statistics, matching logs and historical incidents"):
            st.json(evidence, expanded=False)
        st.subheader("Recommendations")
        for recommendation in state["result"]["recommendations"]:
            st.markdown(f"- {recommendation}")
        st.subheader("Evidence relationships")
        st.plotly_chart(figure(state), use_container_width=True)
        st.subheader("Source documents")
        for doc in state["documents"]:
            with st.expander(doc["document"]):
                st.caption(f"Chunk {doc['id']} · page {doc['page'] or 'text'}")
                st.write(doc["text"])
        pdf = services.report(state)
        st.download_button(
            "Download investigation PDF",
            pdf,
            file_name=f"{state['id']}.pdf",
            mime="application/pdf",
        )
elif page == "AI Chat":
    st.title("Ask the knowledge base")
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.write(message["text"])
    if st.button("Clear chat"):
        st.session_state.messages = []
        st.rerun()
    if question := st.chat_input("Ask about incident documentation", max_chars=1000):
        st.session_state.messages.append(dict(role="user", text=question))
        result = api_client.chat(
            question, session, str(index), allow_llm=not bool(os.getenv("SENTINEL_READ_ONLY"))
        )
        text = (
            result["answer"]
            + "\n\n"
            + "\n".join(f"• {d['document']} — {d['text']}" for d in result["sources"])
        )
        st.session_state.messages.append(dict(role="assistant", text=text))
        st.rerun()
elif page == "Knowledge Base":
    st.title("Knowledge base")
    st.caption("Shared fictional guides and session-private uploads. Maximum 5 MB per file.")
    file = st.file_uploader("Upload a document", type=["pdf", "txt", "csv"])
    if file and st.button("Index document"):
        try:
            rag.upload(file.name, file.getvalue(), uploads, index)
            st.success("Indexed")
        except Exception as error:
            st.error(str(error))
    for path in [*(DATA / "documents").glob("*"), *uploads.glob("*")]:
        with st.expander(f"{path.name} · {path.stat().st_size} bytes"):
            st.write(rag.load_document(path)[0][1][:2000])
            if path.parent == uploads and st.button("Remove", key=path.name):
                rag.remove(path.name, uploads, index)
                st.rerun()
elif page == "History":
    st.title("Investigation history")
    records = database.history(session)
    if not records:
        st.info("No investigations in this session.")
    for state in records:
        with st.expander(f"{state['created']} · {state['question']}"):
            st.write(state["result"])
            st.download_button(
                "Download PDF",
                services.report(state),
                file_name=f"{state['id']}.pdf",
                key=state["id"],
            )
else:
    st.title("Model evaluation")
    st.caption("Evaluation uses synthetic data; results do not establish real-world performance.")
    ml_metrics = json.loads((MODELS / "metrics.json").read_text())
    metrics_columns = st.columns(4)
    for col, name, key in zip(
        metrics_columns,
        ["Precision", "Recall", "F1-score", "PR-AUC"],
        ["precision", "recall", "f1", "pr_auc"],
    ):
        col.metric(name, f"{ml_metrics[key]:.1%}")
    st.caption(f"Isolation Forest held-out test: {ml_metrics['test_records']:,} transactions")
    st.plotly_chart(
        px.imshow(
            ml_metrics["confusion_matrix"],
            text_auto=True,
            x=["Normal", "Anomaly"],
            y=["Normal", "Anomaly"],
            labels={"x": "Predicted", "y": "Actual", "color": "Count"},
            title="Confusion matrix",
        ),
        use_container_width=True,
    )
    path = DATA / "evaluation" / "results.json"
    if path.exists():
        results = json.loads(path.read_text())
        st.subheader("Evidence-only investigation evaluation")
        cols = st.columns(3)
        for col, label, key in zip(
            cols,
            ["Recall@4", "Root cause agreement", "Citation correctness"],
            ["retrieval_recall_at_4", "root_cause_accuracy", "citation_correctness"],
        ):
            col.metric(label, f"{results[key]:.1%}")
        st.caption(
            f"{results['cases']} synthetic questions · average {results['average_seconds']:.2f} seconds · live Gemini: {results['live_gemini']}"
        )
        with st.expander("Per-case results"):
            st.json(results["case_results"], expanded=False)
    else:
        st.info("RAG and investigation evaluation has not yet been run.")
