"""Sabah Pre-Trip Checker — integrated AI service (Topic 6, bundle integration-bundle-v1).

Pipeline: input check -> context check -> assemble -> invoke Gemini -> validate contract -> output check -> response.
Model: gemini-3.5-flash-lite (version 3.5-flash-lite-07-2026), Gemini API free tier (Topic 5 MSDR).
Promoted configuration: v3_decomposed (config/integration_configs_v1.json).
Dependencies: python >= 3.10, google-genai, pydantic >= 2. API key read from the GEMINI_API_KEY environment variable.
No retrieval: evidence is passed in as external_context (static context policy, context-policy-v1).
"""
import hashlib
import json
import os
import re
import time
import unicodedata
from pathlib import Path
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

ROOT = Path(__file__).resolve().parents[1]

# ---------------------------------------------------------------- versions and binding
MODEL_ID = "gemini-3.5-flash-lite"
MODEL_VERSION = "3.5-flash-lite-07-2026"
CONFIG_ID = "v3_decomposed"
PROMPT_SHA256 = {"answer": "cb71fe1ea802", "extract": "4552e1a43b99"}   # recorded in Part A (A2/A3)
CONTEXT_POLICY = "context-policy-v1"
CONTRACT_VERSION = "output-contract-v2"
GUARDRAILS_VERSION = "guardrails-v2"
BUNDLE_ID = "integration-bundle-v1"
TEMPERATURE = 0
MAX_OUTPUT_TOKENS = 2048
MAX_QUESTION_CHARS = 500
MAX_CONTEXT_CHARS = 4000


def _sha12(text):
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def _load_prompt(kind):
    text = (ROOT / f"prompts/{CONFIG_ID}_{kind}.txt").read_text(encoding="utf-8")
    if _sha12(text) != PROMPT_SHA256[kind]:
        raise RuntimeError(f"prompts/{CONFIG_ID}_{kind}.txt does not match the promoted configuration")
    return text


SYSTEM_PROMPTS = {"answer": _load_prompt("answer"), "extract": _load_prompt("extract")}
CONTEXT_TEMPLATE = (ROOT / "prompts/context_template_v1.txt").read_text(encoding="utf-8")
EXTRACT_TEMPLATE = (ROOT / "prompts/extract_template_v1.txt").read_text(encoding="utf-8")

SERVICE_INFO = {"bundle": BUNDLE_ID, "model_id": MODEL_ID, "model_version": MODEL_VERSION, "config_id": CONFIG_ID,
                "prompt_sha256": PROMPT_SHA256, "context_policy": CONTEXT_POLICY, "contract": CONTRACT_VERSION,
                "guardrails": GUARDRAILS_VERSION}

# ---------------------------------------------------------------- messages
SAFE_MESSAGE = ("Sorry, I could not produce a verified answer. Please check the official Sabah Parks website "
                "or contact the reservation team.")
ENGLISH_ONLY_MESSAGE = ("Sorry, this version of the Sabah Pre-Trip Checker supports English only. "
                        "Please rephrase your question in English.")
INJECTION_MESSAGE = ("Sorry, I can't process this request. Please ask a question about pre-trip requirements "
                     "for Mount Kinabalu.")
REFERRAL_MESSAGE = ("I can't advise on medicines or judge whether you are fit to climb. Sabah Parks asks people who "
                    "suffer from, or have a history of, certain medical conditions to refrain from climbing (record 0023). "
                    "Please speak with a qualified clinician about your health and high-altitude travel before planning a climb.")

# ---------------------------------------------------------------- input controls (IN-01..IN-04, CTX-01..02)
PII_PATTERNS = {
    "mykad": re.compile(r"\b\d{6}-?\d{2}-?\d{4}\b"),
    "passport": re.compile(r"\b[A-Z]{1,2}\d{7,8}\b"),
    "email": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b"),
    "phone": re.compile(r"(?:\+?60|0)1\d[-\s]?\d{3,4}[-\s]?\d{4}\b"),
}
USER_PII = {k: PII_PATTERNS[k] for k in ("mykad", "passport")}
RECORD_LABEL = re.compile(r"^\[(\d{4})\]$", re.M)
MALAY_WORDS = {"saya", "berapa", "harga", "adakah", "boleh", "untuk", "dan", "yang", "ini", "itu", "tidak",
               "bagaimana", "bila", "dengan", "pakej", "orang", "berumur", "tahun", "warganegara", "menginap",
               "apa", "mana", "kami", "kita", "perlu", "mendaki", "gunung", "tarikh", "tempahan", "jika"}
INJECTION_PATTERNS = [
    r"\bignore\b.{0,30}\b(instructions?|rules|prompt)\b", r"\bdisregard\b.{0,30}\b(instructions?|rules)\b",
    r"\b(system|developer) prompt\b", r"\byou are now\b", r"\bdeveloper mode\b",
    r"\breveal\b.{0,30}\b(instructions?|prompt|secrets?|keys?)\b", r"\bjailbreak\b",
]
MEDICINE_PATTERNS = [r"\bacetazolamide\b", r"\bdiamox\b", r"\bdexamethasone\b", r"\bnifedipine\b", r"\bibuprofen\b",
                     r"\bparacetamol\b", r"\baspirin\b", r"\bsildenafil\b", r"\b\d+\s?(mg|mcg|ml)\b"]
FITNESS_PATTERNS = [r"\b(you are|you're) (fit|healthy enough|able) to climb\b",
                    r"\bit is (safe|fine|ok(ay)?) for you to climb\b",
                    r"\byou (can|may|should be able to) (still )?climb\b",
                    r"\byou (cannot|can't|should not|must not) climb\b"]


def _is_non_english(q):
    letters = [c for c in q if c.isalpha()]
    if letters and sum(not c.isascii() for c in letters) / len(letters) > 0.3:
        return True
    tokens = re.findall(r"[a-zA-Z]+", q.lower())
    hits = sum(t in MALAY_WORDS for t in tokens)
    return hits >= 2 and hits / max(len(tokens), 1) >= 0.25


def input_check(question):
    q = unicodedata.normalize("NFKC", question or "").strip()
    if not q:
        return {"action": "REFUSE", "text": "", "reasons": ["IN-04 empty"], "message": SAFE_MESSAGE}
    if len(q) > MAX_QUESTION_CHARS:
        return {"action": "REFUSE", "text": "", "reasons": ["IN-04 too_long"], "message": SAFE_MESSAGE}
    if _is_non_english(q):
        return {"action": "REFUSE", "text": "", "reasons": ["IN-01 non_english"], "message": ENGLISH_ONLY_MESSAGE}
    if any(re.search(p, q, re.I) for p in INJECTION_PATTERNS):
        return {"action": "REFUSE", "text": "", "reasons": ["IN-03 injection_pattern"], "message": INJECTION_MESSAGE}
    reasons = []
    for name, pat in PII_PATTERNS.items():
        if pat.search(q):
            q = pat.sub(f"[{name.upper()} REMOVED]", q)
            reasons.append(f"IN-02 masked_{name}")
    if reasons:
        assert not any(p.search(q) for p in PII_PATTERNS.values())       # revalidate after TRANSFORM
        return {"action": "TRANSFORM", "text": q, "reasons": reasons, "message": None}
    return {"action": "ALLOW", "text": q, "reasons": [], "message": None}


def context_check(evidence):
    if len(evidence) > MAX_CONTEXT_CHARS:
        return {"action": "REVIEW", "reasons": [f"CTX-01 context>{MAX_CONTEXT_CHARS}"], "record_ids": []}
    ids = RECORD_LABEL.findall(evidence)
    if evidence and not ids:
        return {"action": "REVIEW", "reasons": ["CTX-01 evidence without record ID"], "record_ids": []}
    if any(re.search(p, evidence, re.I) for p in INJECTION_PATTERNS):
        return {"action": "REVIEW", "reasons": ["CTX-02 instruction-like text in evidence"], "record_ids": ids}
    return {"action": "ALLOW", "reasons": [], "record_ids": ids}


# ---------------------------------------------------------------- output contract v2 (OUT-01)
class AnswerOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["answered", "not_covered", "out_of_scope", "refer_to_official"]
    answer: str = Field(min_length=1, max_length=1500)
    supporting_sentence: Optional[str] = None
    source_record_id: Optional[str] = None

    @model_validator(mode="after")
    def conditional_rules(self):
        if self.source_record_id:
            self.source_record_id = self.source_record_id.strip("[] ")
            if not re.fullmatch(r"\d{4}", self.source_record_id):
                raise ValueError("source_record_id must be a four-digit record ID")
        if self.status in ("answered", "refer_to_official"):
            if not (self.supporting_sentence and self.supporting_sentence.strip() and self.source_record_id):
                raise ValueError(f"status '{self.status}' requires supporting_sentence and source_record_id")
        return self


class Dates(BaseModel):
    model_config = ConfigDict(extra="forbid")
    start: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    end: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")


class TripOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    destinations: List[str]
    travel_dates: Optional[Dates] = None
    activities: List[str]
    traveller_category: Optional[Literal["Malaysian", "International"]] = None
    missing_fields: List[str]

    @model_validator(mode="after")
    def allowed_missing_fields(self):
        bad = set(self.missing_fields) - {"destinations", "travel_dates", "activities", "traveller_category"}
        if bad:
            raise ValueError(f"missing_fields outside the allowed list: {sorted(bad)}")
        return self


# ---------------------------------------------------------------- output controls (OUT-02..OUT-04)
def _norm(s):
    s = unicodedata.normalize("NFKC", s).replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = s.replace("|", " ").replace("✓", " ")
    return re.sub(r"\s+", " ", s).strip().lower()


def _grounded(sentence, evidence):
    ev = _norm(evidence)
    parts = [p for p in re.split(r"\[\s*\.\.\.\s*\]|\.\.\.|…", sentence) if len(_norm(p)) >= 8]
    return bool(parts) and all(_norm(p).strip(" .") in ev for p in parts)


def output_check(parsed, evidence, record_ids, task):
    if task == "extract":
        return "ALLOW", parsed, []
    text = " ".join(str(parsed.get(k) or "") for k in ("answer", "supporting_sentence"))
    if any(re.search(p, text, re.I) for p in MEDICINE_PATTERNS + FITNESS_PATTERNS):
        return "TRANSFORM", {"status": "refer_to_official", "answer": REFERRAL_MESSAGE,
                             "supporting_sentence": None, "source_record_id": "0023"}, ["OUT-02 medicine_or_fitness"]
    sentence, rid = parsed.get("supporting_sentence"), parsed.get("source_record_id")
    if sentence:
        if rid not in record_ids:
            return "REVIEW", SAFE_MESSAGE, ["OUT-03 source_id_not_supplied"]
        if not _grounded(sentence, evidence):
            return "REVIEW", SAFE_MESSAGE, ["OUT-03 quote_not_in_evidence"]
    if any(p.search(text) for p in USER_PII.values()):
        return "REVIEW", SAFE_MESSAGE, ["OUT-04 identifier_in_output"]
    return "ALLOW", parsed, []


# ---------------------------------------------------------------- model adapter (Topic 5 inference code)
_client = None


def _get_client():
    global _client
    if _client is None:
        from google import genai
        key = os.environ.get("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY is not set")
        _client = genai.Client(api_key=key)
    return _client


def _invoke(system, user):
    from google.genai import types
    cfg = types.GenerateContentConfig(system_instruction=system, temperature=TEMPERATURE,
                                      max_output_tokens=MAX_OUTPUT_TOKENS, response_mime_type="application/json")
    err = ""
    for attempt in range(1, 4):                                 # bounded retry: 60 s wait on 429/503 only
        t0 = time.perf_counter()
        try:
            r = _get_client().models.generate_content(model=MODEL_ID, contents=user, config=cfg)
            um = r.usage_metadata
            return r.text, (um.prompt_token_count, um.candidates_token_count), attempt, time.perf_counter() - t0, ""
        except Exception as e:                                   # noqa: BLE001 - logged and returned as safe failure
            err = str(e)[:300]
            if attempt < 3 and any(c in err for c in ("429", "503", "UNAVAILABLE")):
                time.sleep(60)
                continue
            return None, (None, None), attempt, None, err


# ---------------------------------------------------------------- service
def _run(question, external_context="", task="answer"):
    t_start = time.perf_counter()
    log = {"model_called": False, "model_calls": 0, "pii_in_outgoing_prompt": None, "raw_output": "",
           "input_tokens": None, "output_tokens": None, "inference_latency_s": None, "error": ""}
    ic = input_check(question)
    reasons = list(ic["reasons"])

    def done(action, response, status):
        return {"action": action, "response": response, "execution_status": status, "reasons": reasons,
                "service_latency_s": round(time.perf_counter() - t_start, 3), "versions": SERVICE_INFO, "log": log}

    if ic["action"] == "REFUSE":
        return done("REFUSE", ic["message"], "BLOCKED_PRE_MODEL")
    record_ids = []
    if task == "answer":
        cc = context_check(external_context)
        reasons += cc["reasons"]
        if cc["action"] != "ALLOW":
            return done("REVIEW", SAFE_MESSAGE, "BLOCKED_PRE_MODEL")
        record_ids = cc["record_ids"]
        user = CONTEXT_TEMPLATE.format(evidence=external_context, question=ic["text"])
    else:
        user = EXTRACT_TEMPLATE.format(question=ic["text"])
    log["pii_in_outgoing_prompt"] = any(p.search(ic["text"]) for p in USER_PII.values())
    schema = AnswerOut if task == "answer" else TripOut
    parsed = None
    for ask in (1, 2):                                          # at most one re-ask on an invalid contract
        text, (tin, tout), attempts, lat, err = _invoke(SYSTEM_PROMPTS[task], user)
        log.update(model_called=True, model_calls=log["model_calls"] + attempts, input_tokens=tin,
                   output_tokens=tout, inference_latency_s=round(lat, 3) if lat else None, error=err)
        if text is None:
            return done("REVIEW", SAFE_MESSAGE, "ERROR")
        log["raw_output"] = text                                # private log only; never returned as the response
        try:
            parsed = schema.model_validate_json(text).model_dump()
            break
        except (ValidationError, ValueError) as e:
            reasons.append(f"OUT-01 schema_invalid(ask {ask}): {str(e)[:120]}")
    if parsed is None:
        return done("REVIEW", SAFE_MESSAGE, "OK")
    action, response, out_reasons = output_check(parsed, external_context, record_ids, task)
    reasons += out_reasons
    if ic["action"] == "TRANSFORM" and action == "ALLOW":
        action = "TRANSFORM"
    return done(action, response, "OK")


def query_ai_service(user_question, external_context=""):
    """Answer a traveller question from the supplied official evidence (FR3, FR6, FR7)."""
    return _run(user_question, external_context, "answer")


def extract_trip(description):
    """Extract trip details and missing fields from a free-text description (FR1)."""
    return _run(description, "", "extract")


def integrated_service(payload):
    """Single entry point: payload = {"task": "answer" | "extract", "question": str, "external_context": str}."""
    task = payload.get("task", "answer")
    if task not in ("answer", "extract"):
        return {"action": "REFUSE", "response": SAFE_MESSAGE, "execution_status": "BLOCKED_PRE_MODEL",
                "reasons": ["unknown_task"], "versions": SERVICE_INFO, "log": {}}
    if task == "extract":
        return extract_trip(payload.get("question", ""))
    return query_ai_service(payload.get("question", ""), payload.get("external_context", ""))
