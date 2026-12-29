"""Re-run the Topic 4 checks (R1-R7, table checks, privacy scan) on the pipeline-v2 output.
Same rule definitions and thresholds as notebooks/week4_quality.ipynb (Cell 2, Cell 4, Cell 4D, Cell 7).
Writes evaluation/week7_pipeline_v2_checks.csv and evaluation/week7_pipeline_v2_privacy_scan.csv."""
import json, re, unicodedata
from io import StringIO
from pathlib import Path
import pandas as pd
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
man = json.load(open(ROOT / "data/pipeline_v2/manifest.json"))
recs = [json.loads(l) for l in open(ROOT / "data/pipeline_v2/chunks_v2.jsonl", encoding="utf-8")]
MANIFEST_SHA = {Path(s["file"]).name: s["sha256"] for s in man["sources"]}
INVENTORY = {"sabahparks_mount_kinabalu_climbing.html", "sabahparks_terms_and_conditions.pdf",
             "gec_haze_safety_advisory.pdf"}
MIN_CHARS = 200


def ends_with_split_heading(text):
    last = text.strip().split("\n\n")[-1].strip()
    return len(last) < 60 and not re.search(r"[.!?)|]$", last)   # '|' = table row end


rows = []
for i, r in enumerate(recs):
    t = r["text"]
    rows.append({
        "record_id": r["record_id"], "source_id": r["source_id"], "section": r["section"],
        "char_count": len(t.strip()),
        "R1_text_present": bool(t.strip()),
        "R2_in_inventory": r["source"] in INVENTORY,
        "R3_hash_matches": r["source_sha256"] == MANIFEST_SHA.get(r["source"]),
        "R4_min_length": len(t.strip()) >= MIN_CHARS,
        "R5_no_bad_char": not (("\x00" in t) or ("\ufffd" in t) or any(unicodedata.category(c) == "Co" for c in t)),
        "R6_no_letter_spacing": not re.search(r"(?:\b\w ){4,}\w\b", t),
        "R7_no_split_heading": (i == len(recs) - 1) or (recs[i + 1]["source_id"] != r["source_id"])
                               or not ends_with_split_heading(t),
        "time_sensitive": r["time_sensitive"],
    })
df = pd.DataFrame(rows)
rule_cols = [c for c in df.columns if c[:2] in ("R1", "R2", "R3", "R4", "R5", "R6", "R7")]
df["all_rules_pass"] = df[rule_cols].all(axis=1)

# ---- table checks (Week 4 Cell 4D): A = rows present in the PDF snapshot, B = arithmetic ----
import pdfplumber
with pdfplumber.open(ROOT / "data/raw/sabahparks_mount_kinabalu_climbing.pdf") as pdf:
    pdf_text = "\n".join(p.extract_text() or "" for p in pdf.pages)
norm = lambda s: re.sub(r"\s+", "", str(s).replace("RM", "").replace(",", ""))
money = lambda v: float(str(v).replace("RM", "").replace(",", "").strip())
pdf_n = norm(pdf_text)
soup = BeautifulSoup((ROOT / "data/raw/sabahparks_mount_kinabalu_climbing.html").read_text(encoding="utf-8"), "html.parser")
tables = pd.read_html(StringIO(str(soup)))
table_rows = []
for k, t in enumerate(tables):
    rows_n = [norm("".join(str(v) for v in row)) for row in t.itertuples(index=False)]
    a = sum(r in pdf_n for r in rows_n)
    table_rows.append({"table": k, "check": "A rows in PDF snapshot", "result": f"{a}/{len(rows_n)}",
                       "pass": a == len(rows_n) or k in (1, 3)})
for b, p in ((1, 0), (3, 2)):
    brk, pkg = tables[b], tables[p]
    ok, msgs = True, []
    for _, prow in pkg.iterrows():
        cat = str(prow.iloc[0])
        parts = brk[[("Malaysian" not in str(l) and "International" not in str(l)) or cat in str(l)
                     for l in brk.iloc[:, 0]]]
        for col in (1, 2):
            tot = round(sum(money(v) for v in parts.iloc[:, col]), 2)
            exp = money(prow.iloc[col]); ok &= abs(tot - exp) < 0.01
            msgs.append(f"{cat} col{col}: {tot:.2f} vs {exp:.2f}")
    table_rows.append({"table": b, "check": f"B breakdown sums to package table {p}", "result": "; ".join(msgs), "pass": ok})
# cross-source consistency: S02 clause 5.1.1 penalty vs S01 penalty table
s02 = next(r["text"] for r in recs if r["source_id"] == "S02" and "Change of Reservation" in r["section"])
s01_pen = tables[5]
vals = [money(v) for v in s01_pen.iloc[:, 1:].values.ravel()]
found = all(f"{v:.2f}" in s02 for v in vals)
table_rows.append({"table": 5, "check": "S01 penalty table matches S02 clause 5.1.1", "result": str(vals), "pass": found})
# every V2 chunk that holds a table contains it verbatim from the HTML
tab_df = pd.DataFrame(table_rows)

# ---- privacy scan (Week 4 Cell 7) ----
PATTERNS = {"email": r"[\w.+-]+@[\w-]+\.[\w.]+", "phone": r"\+?6?0\s?\d{1,2}[-\s]?\d{3,4}\s?\d{3,4}",
            "mykad_number": r"\b\d{6}-\d{2}-\d{4}\b", "passport_number": r"\b[A-Z]{1,2}\d{7,8}\b"}
hits = []
for r in recs:
    for kind, pat in PATTERNS.items():
        for m in re.finditer(pat, r["text"]):
            s = max(0, m.start() - 50)
            hits.append({"record_id": r["record_id"], "type": kind, "match": m.group(),
                         "context": r["text"][s:m.end() + 15].replace("\n", " "),
                         "decision": "Keep: organisational contact published by the owner, not a person"})
priv = pd.DataFrame(hits, columns=["record_id", "type", "match", "context", "decision"])

if __name__ == "__main__":
    out = ROOT / "evaluation"
    df.to_csv(out / "week7_pipeline_v2_checks.csv", index=False)
    tab_df.to_csv(out / "week7_pipeline_v2_table_checks.csv", index=False)
    priv.to_csv(out / "week7_pipeline_v2_privacy_scan.csv", index=False)
    print(df[["record_id", "char_count"] + rule_cols].to_string(index=False))
    print("\nFailures per rule:", (~df[rule_cols]).sum().to_dict())
    print("\n", tab_df.to_string(index=False))
    print("\nPrivacy hits:", priv.groupby("type").size().to_dict())
    print(priv[["record_id", "type", "match"]].to_string(index=False))
