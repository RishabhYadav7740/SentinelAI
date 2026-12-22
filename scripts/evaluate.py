import json
import time
from backend.config import DATA
from ai.workflow import investigate


def evaluate():
    cases = json.loads((DATA / "evaluation" / "scenarios.json").read_text())
    retrieved = correct = relevant = valid_citations = total_citations = 0
    rejection_total = rejection_correct = 0
    details = []
    start = time.perf_counter()
    for case in cases:
        state = investigate(case["question"], allow_llm=False)
        verified = state["result"]["verified"]
        code = verified[0]["code"] if verified else None
        expected = case["expected_code"]
        correct += code == expected
        found = None
        if case.get("expected_document"):
            relevant += 1
            found = any(d["document"] == case["expected_document"] for d in state["documents"])
            retrieved += found
        if expected is None:
            rejection_total += 1
            rejection_correct += code is None
        metadata = {d["id"]: d for d in state["documents"]}
        for candidate in verified:
            for citation in candidate["citations"]:
                total_citations += 1
                valid_citations += (
                    citation in metadata and candidate["code"] in metadata[citation]["text"]
                )
        details.append(
            dict(question=case["question"], expected=expected, predicted=code, retrieved=found)
        )
    results = dict(
        mode="Evidence-only synthetic evaluation",
        cases=len(cases),
        root_cause_accuracy=correct / len(cases),
        retrieval_recall_at_4=retrieved / max(1, relevant),
        citation_correctness=valid_citations / max(1, total_citations),
        citations_checked=total_citations,
        insufficient_evidence_accuracy=rejection_correct / max(1, rejection_total),
        average_seconds=(time.perf_counter() - start) / len(cases),
        live_gemini="Not evaluated",
        case_results=details,
    )
    (DATA / "evaluation" / "results.json").write_text(json.dumps(results, indent=2))
    print({key: value for key, value in results.items() if key != "case_results"})


if __name__ == "__main__":
    evaluate()
