"""Sabah Pre-Trip Checker — retrieval for V2 (Topic 7, retrieval-v1).

Replaces the hand-linked static evidence of V1 with evidence retrieved from the pipeline-v2 corpus
(data/pipeline_v2/chunks_v2.jsonl). The model, prompts, output contract and guardrails are unchanged:
retrieved chunks are passed to the V1 service through `external_context`, in the same
`[NNNN]` labelled format that context-policy-v1 checks (CTX-01, CTX-02).

Methods compared in Part A2 (config/retrieval_v1.json records the adopted one):
  bm25         sparse keyword ranking (rank_bm25)
  dense        sentence embedding + cosine similarity (sentence-transformers)
  hybrid       reciprocal rank fusion (RRF) of bm25 and dense
  hybrid_rerank  hybrid top-N, reordered by a cross-encoder
Every method runs after the same site filter (Topic 4 condition 1: Mount Kinabalu only).
"""
import json
import re
import time
from pathlib import Path

from rank_bm25 import BM25Okapi

ROOT = Path(__file__).resolve().parents[1]
CORPUS_PATH = ROOT / "data" / "pipeline_v2" / "chunks_v2.jsonl"
RETRIEVAL_VERSION = "retrieval-v1"
MAX_CONTEXT_CHARS = 4000          # same limit as context-policy-v1 (CTX-01)
EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
RERANK_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
RRF_K = 60

# Topic 4 condition 1: only Mount Kinabalu is covered; other Sabah destinations -> not_covered.
COVERED_SITES = {"mount_kinabalu", "all_sabah"}
UNCOVERED_SITES = [
    "sipadan", "mabul", "kapalai", "semporna", "tunku abdul rahman", "tar park", "manukan", "sapi",
    "mamutik", "gaya island", "pulau gaya", "sulug", "danum", "kinabatangan", "sepilok", "tabin",
    "turtle island", "selingan", "pulau tiga", "crocker range", "tawau hills", "mantanani", "tip of borneo",
    "maliau", "imbak", "lankayan", "layang-layang", "tun sakaran",
]
STOPWORDS = set("""a an the and or of to in on at for from by with is are was were be been being do does did
i me my we our you your it its this that these those can could should would will shall may might must
what which who whom when where why how there here any some please about if than then so as into""".split())


def tokenize(text):
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOPWORDS]


def load_corpus(path=CORPUS_PATH):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def record_label(record_id):
    """s01-v2-0004 -> 1004 ; s02-v2-0003 -> 2003 (4 digits, as CTX-01 expects)."""
    m = re.match(r"s(\d\d)-v2-(\d{4})$", record_id)
    if not m:
        raise ValueError(f"unexpected record_id {record_id}")
    return f"{int(m.group(1))}{m.group(2)[1:]}"


def site_filter(question):
    """Returns (allowed, reason). A question naming an uncovered site, without naming Kinabalu, is blocked."""
    q = question.lower()
    named = [s for s in UNCOVERED_SITES if s in q]
    if named and "kinabalu" not in q:
        return False, f"uncovered site: {named[0]}"
    return True, ""


class Retriever:
    def __init__(self, method="bm25", top_k=3, rerank_pool=10, corpus=None):
        self.method, self.top_k, self.rerank_pool = method, top_k, rerank_pool
        self.docs = [d for d in (corpus or load_corpus()) if d["site"] in COVERED_SITES]
        self.bm25 = BM25Okapi([tokenize(d["text"]) for d in self.docs])
        self._embedder = self._doc_emb = self._reranker = None
        if method in ("dense", "hybrid", "hybrid_rerank"):
            from sentence_transformers import SentenceTransformer
            self._embedder = SentenceTransformer(EMBED_MODEL)
            self._doc_emb = self._embedder.encode([d["text"] for d in self.docs], normalize_embeddings=True)
        if method == "hybrid_rerank":
            from sentence_transformers import CrossEncoder
            self._reranker = CrossEncoder(RERANK_MODEL)

    # ---- rankings: lists of document indices, best first ----
    def _rank_bm25(self, q):
        scores = self.bm25.get_scores(tokenize(q))
        return sorted(range(len(self.docs)), key=lambda i: -scores[i])

    def _rank_dense(self, q):
        qv = self._embedder.encode([q], normalize_embeddings=True)[0]
        scores = self._doc_emb @ qv
        return sorted(range(len(self.docs)), key=lambda i: -scores[i])

    def _rank_hybrid(self, q):
        fused = {}
        for ranking in (self._rank_bm25(q), self._rank_dense(q)):
            for r, i in enumerate(ranking):
                fused[i] = fused.get(i, 0.0) + 1.0 / (RRF_K + r + 1)
        return sorted(fused, key=lambda i: -fused[i])

    def _rank(self, q):
        if self.method == "bm25":
            return self._rank_bm25(q)
        if self.method == "dense":
            return self._rank_dense(q)
        ranking = self._rank_hybrid(q)
        if self.method == "hybrid_rerank":
            pool = ranking[: self.rerank_pool]
            scores = self._reranker.predict([(q, self.docs[i]["text"]) for i in pool])
            ranking = [i for _, i in sorted(zip(scores, pool), key=lambda x: -x[0])]
        return ranking

    def search(self, question, k=None):
        """Top-k records after the site filter. Returns (records, trace)."""
        t0 = time.perf_counter()
        allowed, reason = site_filter(question)
        if not allowed:
            return [], {"filtered": True, "reason": reason, "ms": (time.perf_counter() - t0) * 1000}
        idx = self._rank(question)[: (k or self.top_k)]
        return [self.docs[i] for i in idx], {"filtered": False, "reason": "",
                                            "ms": (time.perf_counter() - t0) * 1000}

    def build_context(self, question):
        """Labelled evidence for external_context, kept within MAX_CONTEXT_CHARS.
        A chunk that does not fit is skipped and reported in the trace (never truncated silently)."""
        records, trace = self.search(question)
        blocks, used, skipped = [], [], []
        for r in records:
            block = f"[{record_label(r['record_id'])}]\n{r['text']}"
            if len("\n\n".join(blocks + [block])) > MAX_CONTEXT_CHARS:
                skipped.append(r["record_id"])
                continue
            blocks.append(block)
            used.append(r["record_id"])
        trace.update({"method": self.method, "retrieval_version": RETRIEVAL_VERSION,
                      "record_ids": used, "skipped_for_budget": skipped})
        return "\n\n".join(blocks), trace
