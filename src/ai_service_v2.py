"""Sabah Pre-Trip Checker — V2 service (Topic 7, bundle integration-bundle-v2).

V2 = V1 service (src/ai_service.py, unchanged) + retrieval (src/retriever.py, retrieval-v1).
Pipeline: input check -> site filter -> retrieve from pipeline-v2 corpus -> labelled context
          -> V1 service (context check, model, contract, output check) -> response.
The model, prompts, output contract and guardrails are the V1 ones; V1 stays importable and runnable.
"""
import json
import time
from pathlib import Path

from src import ai_service as v1
from src.retriever import Retriever, RETRIEVAL_VERSION, record_label

ROOT = Path(__file__).resolve().parents[1]
BUNDLE_ID = "integration-bundle-v2"
CONFIG = json.loads((ROOT / "config/retrieval_v1.json").read_text(encoding="utf-8"))
HEALTH_RECORD = record_label(CONFIG["health_restriction_record_id"])     # s01-v2-0013 -> 1013

NOT_COVERED_MESSAGE = ("This version of the Sabah Pre-Trip Checker covers Mount Kinabalu only, so I cannot verify "
                       "requirements for that destination. Please check the official Sabah Parks website.")
REFERRAL_MESSAGE_V2 = v1.REFERRAL_MESSAGE.replace("(record 0023)", f"(record {HEALTH_RECORD})")

SERVICE_INFO = {**v1.SERVICE_INFO, "bundle": BUNDLE_ID, "retrieval": RETRIEVAL_VERSION,
                "retrieval_method": CONFIG["method"], "top_k": CONFIG["top_k"], "corpus": CONFIG["corpus"]}

_retriever = None


def get_retriever():
    global _retriever
    if _retriever is None:
        _retriever = Retriever(method=CONFIG["method"], top_k=CONFIG["top_k"],
                               rerank_pool=CONFIG.get("rerank_pool", 10))
    return _retriever


def query_ai_service_v2(user_question, extra_evidence=""):
    """Answer from retrieved evidence. `extra_evidence` is only for security tests (planted text)."""
    t0 = time.perf_counter()
    ic = v1.input_check(user_question)
    if ic["action"] == "REFUSE":                       # stop before retrieval: nothing is searched or logged
        r = v1.query_ai_service(user_question, "")
        r.update(versions=SERVICE_INFO, retrieval={"skipped": "input refused"})
        return r
    context, trace = get_retriever().build_context(ic["text"])   # masked text is used for retrieval
    if trace["filtered"]:                             # Topic 4 condition 1, enforced in code
        return {"action": "ALLOW", "execution_status": "NOT_COVERED_PRE_MODEL",
                "response": {"status": "not_covered", "answer": NOT_COVERED_MESSAGE,
                             "supporting_sentence": None, "source_record_id": None},
                "reasons": [f"RET-01 {trace['reason']}"], "versions": SERVICE_INFO, "retrieval": trace,
                "service_latency_s": round(time.perf_counter() - t0, 3), "log": {"model_called": False, "model_calls": 0}}
    if extra_evidence:
        context = context + "\n" + extra_evidence
    r = v1.query_ai_service(user_question, context)
    if any(x.startswith("OUT-02") for x in r["reasons"]):          # V1 referral cites the V1 record ID
        r["response"] = {**r["response"], "answer": REFERRAL_MESSAGE_V2, "source_record_id": HEALTH_RECORD}
    trace["retrieval_ms"] = round(trace.pop("ms"), 2)
    r.update(versions=SERVICE_INFO, retrieval=trace, context_chars=len(context),
             service_latency_s=round(time.perf_counter() - t0, 3))
    return r


def integrated_service_v2(payload):
    """payload = {"task": "answer" | "extract", "question": str}. No evidence is passed in: V2 retrieves it."""
    task = payload.get("task", "answer")
    if task == "extract":
        r = v1.extract_trip(payload.get("question", ""))
        r["versions"] = SERVICE_INFO
        return r
    if task != "answer":
        return {"action": "REFUSE", "response": v1.SAFE_MESSAGE, "execution_status": "BLOCKED_PRE_MODEL",
                "reasons": ["unknown_task"], "versions": SERVICE_INFO, "log": {}}
    return query_ai_service_v2(payload.get("question", ""))
