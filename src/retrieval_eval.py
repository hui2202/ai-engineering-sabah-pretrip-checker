"""Retrieval checks for Part A2: fact recall@k, hit@k and MRR on the development queries.
A query's 'facts' are answer-bearing phrases; a retrieved chunk is relevant if it contains one.
Defining relevance by phrase (not by record ID) lets the same queries score the V1 and V2 corpora."""
import json, statistics, time
from pathlib import Path
import pandas as pd
from src.retriever import Retriever, load_corpus

ROOT = Path(__file__).resolve().parents[1]


def load_dev(path=ROOT / "evaluation/week7_retrieval_dev_queries.json"):
    return json.load(open(path, encoding="utf-8"))


def v1_corpus():
    """Week 4 reviewed corpus (27 chunks, S01 only) in the V2 record shape."""
    out = []
    for line in open(ROOT / "data/prepared_chunks_clean.jsonl", encoding="utf-8"):
        r = json.loads(line)
        out.append({"record_id": r["metadata"]["record_id"], "text": r["text"], "site": "mount_kinabalu",
                    "source_id": "S01"})
    return out


def score_query(q, records, filtered, k):
    if q["type"] == "not_covered":
        return {"fact_recall": float(filtered), "hit": float(filtered), "rr": float(filtered)}
    texts = [r["text"] for r in records[:k]]
    found = [any(f in t for t in texts) for f in q["facts"]]
    rr = next((1 / (i + 1) for i, t in enumerate(texts) if any(f in t for f in q["facts"])), 0.0)
    return {"fact_recall": sum(found) / len(found), "hit": float(any(found)), "rr": rr}


def run(method, corpus_name="v2", k=3, repeats=3, retriever=None):
    corpus = load_corpus() if corpus_name == "v2" else v1_corpus()
    r = retriever or Retriever(method=method, top_k=k, corpus=corpus)
    rows = []
    for q in load_dev():
        times, ranked_ids = [], []
        for _ in range(repeats):                    # rankings are deterministic; repeats measure time
            t0 = time.perf_counter()
            recs, trace = r.search(q["question"], k=k)
            times.append((time.perf_counter() - t0) * 1000)
            ranked_ids.append(tuple(x["record_id"] for x in recs))
        s = score_query(q, recs, trace["filtered"], k)
        rows.append({"method": method, "corpus": corpus_name, "k": k, "query_id": q["id"], "type": q["type"],
                     **s, "top_ids": " ".join(ranked_ids[-1]), "same_ranking_all_runs": len(set(ranked_ids)) == 1,
                     "median_ms": statistics.median(times)})
    return pd.DataFrame(rows)


def summarise(df):
    g = df.groupby(["method", "corpus", "type"])[["fact_recall", "hit", "rr"]].mean().round(3)
    overall = df.groupby(["method", "corpus"]).agg(
        fact_recall=("fact_recall", "mean"), hit=("hit", "mean"), mrr=("rr", "mean"),
        median_ms=("median_ms", "median"), deterministic=("same_ranking_all_runs", "all")).round(3)
    return g, overall
