"""Pipeline V2 (Topic 4 condition 2): heading-aware chunks from the HTML snapshot of S01,
plus S02 (terms PDF, clause-aware) and S03 (haze poster, English blocks only, secondary).

Output: data/pipeline_v2/chunks_v2.jsonl  (one JSON record per chunk)
"""
import hashlib, json, re, unicodedata, datetime
from io import StringIO
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup, NavigableString, Tag

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "pipeline_v2"
PIPELINE_VERSION = "pipeline-v2"
MAX_CHARS = 1500
MIN_GROUP = 450   # sibling sections shorter than this are grouped          # sections longer than this are split at h4 / paragraph boundaries
REVERIFY_BY = "2027-02-06"  # Topic 4 condition 3: 90 days from the earliest retrieval (2026-11-08)

SOURCES = {
    "S01": {"file": "sabahparks_mount_kinabalu_climbing.html", "site": "mount_kinabalu",
            "role": "primary", "owner": "Sabah Parks", "retrieved": "2026-11-25T07:15:17Z",
            "url": "https://sabahparks.org.my/services/mount-kinabalu-climbing"},
    "S02": {"file": "sabahparks_terms_and_conditions.pdf", "site": "mount_kinabalu",
            "role": "primary", "owner": "Sabah Parks", "retrieved": "2026-11-08",
            "url": "https://reservation.sabahparks.org.my/files/TermsandCondition.pdf"},
    "S03": {"file": "gec_haze_safety_advisory.pdf", "site": "all_sabah",
            "role": "secondary", "owner": "Global Environment Centre (NGO)", "retrieved": "2026-11-08",
            "url": "https://gec.org.my/wp-content/uploads/2025/07/20250723_haze_a4_poster_01.pdf"},
}
# Topic 4 B2: the Week 4 HTML table captions, kept so tables carry their meaning
TABLE_CAPTIONS = [
    "Lemaing Hostel package price per person (2026 rates, incl. 7% service charge)",
    "Lemaing Hostel package breakdown per person (RM)",
    "Panalaban Hostel package price per person (2026 rates, incl. 7% service charge)",
    "Panalaban Hostel package breakdown per person (RM)",
    "Conservation fee per person (paid cashless at the park)",
    "Date-change penalty per climber",
]
DROP_H2 = {"Website Traffic", "TAVI"}   # site widgets, not trip rules
DROP_LINES = {"View the 2026 package posters"}   # label for poster images (no text content)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def clean(text):
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Co")  # R5 icon glyphs
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def time_sensitive(text):
    return bool(re.search(r"\b20\d\d\b|RM ?\d|price|fee|penalt|slot|booking status", text, re.I))


# ---------------- S01: HTML, heading-aware ----------------
def table_md(table, caption):
    df = pd.read_html(StringIO(str(table)))[0]
    for col in df.columns[1:]:
        df[col] = [f"{v:.2f}" if isinstance(v, float) else v for v in df[col]]
    return f"{caption}\n\n" + df.to_markdown(index=False, disable_numparse=True)


def is_label(t):
    return len(t) < 60 and not re.search(r"[.!?)]$", t)


def s01_sections():
    soup = BeautifulSoup((RAW / SOURCES["S01"]["file"]).read_text(encoding="utf-8"), "html.parser")
    for t in soup(["script", "style", "noscript", "svg", "button"]):
        t.decompose()
    main = soup.find("h1").find_parent("main")
    tables = main.find_all("table")
    if len(tables) != len(TABLE_CAPTIONS):
        raise ValueError(f"Expected {len(TABLE_CAPTIONS)} tables, found {len(tables)}: page layout changed")
    sections, h2 = [], None
    cur = None

    # A label placed just before a heading in the page markup (step number "02", pill
    # "At the park · cash", eyebrow "Five days before your climb") belongs to that heading.
    label_of = {}
    for h in main.find_all(["h2", "h3"]):
        prev = h.find_previous_sibling()
        if prev is not None and prev.name == "span":
            label_of[id(h)] = prev
    label_ids = {id(x) for x in label_of.values()}

    def start(h2_title, h3_title, h):
        lab = label_of.get(id(h))
        return {"h2": h2_title, "h3": h3_title,
                "parts": [("text", lab.get_text(" ", strip=True))] if lab is not None else []}

    for el in main.descendants:
        if isinstance(el, Tag) and el.name in ("h1", "h2", "h3"):
            title = el.get_text(" ", strip=True)
            new = start(h2 if el.name == "h3" else title, title if el.name == "h3" else None, el)
            if el.name in ("h1", "h2"):
                h2 = title
            cur = new
            sections.append(cur)
        elif isinstance(el, Tag) and el.name == "h4":
            cur["parts"].append(("h4", el.get_text(" ", strip=True)))
        elif isinstance(el, Tag) and el.name == "table":
            k = tables.index(el)
            cur["parts"].append(("table", table_md(el, TABLE_CAPTIONS[k])))
        elif isinstance(el, NavigableString) and cur is not None:
            if el.find_parent(["table", "h1", "h2", "h3", "h4"]):
                continue
            if any(id(p) in label_ids for p in el.parents):
                continue
            link = el.find_parent("a")
            if link is not None and not re.search(r"\d", link.get_text()):
                continue   # navigation / call-to-action buttons; links with a phone number are kept
            s = str(el).strip()
            if s and s not in DROP_LINES:
                cur["parts"].append(("text", s))
    return [s for s in sections if s["h2"] not in DROP_H2]


def render(parts):
    out = []
    for kind, s in parts:
        out.append({"h4": "#### ", "h3": "### "}.get(kind, "") + s)
    return clean("\n\n".join(out))


def split_long(parts):
    """Split a long section at h4 boundaries, never leaving an h4 at the end of a piece."""
    pieces, cur = [], []
    for p in parts:
        if p[0] == "h4" and cur and len(render(cur)) > MAX_CHARS // 2:
            pieces.append(cur); cur = []
        cur.append(p)
    if cur:
        pieces.append(cur)
    return pieces


def build_s01():
    meta = SOURCES["S01"]
    digest = sha256(RAW / meta["file"])
    records = []
    secs = s01_sections()
    # merge an h2 intro that has no h3 and little text into the next section (avoids fragments)
    merged, carry = [], []
    for s in secs:
        if s["h3"] is None and len(render(s["parts"])) < 200:
            carry += [("text", s["h2"])] + s["parts"] if s["parts"] else []
            continue
        if carry:
            s = {**s, "parts": carry + s["parts"]}; carry = []
        merged.append(s)
    grouped = []
    for s in merged:   # group small sibling sections (same h2) so no chunk is a fragment (R4)
        prev = grouped[-1] if grouped else None
        small = len(render(s["parts"])) < MIN_GROUP // 2
        if prev and prev["h2"] == s["h2"] and s["h3"] and (len(render(prev["parts"])) < MIN_GROUP or small):
            prev["parts"] += [("h3", s["h3"])] + s["parts"]
            prev["titles"].append(s["h3"])
        else:
            grouped.append({**s, "titles": [s["h3"]] if s["h3"] else []})
    for s in grouped:
        s["h3"] = " / ".join(s["titles"]) or None
    for s in grouped:
        pieces = split_long(s["parts"]) if len(render(s["parts"])) > MAX_CHARS else [s["parts"]]
        for j, piece in enumerate(pieces):
            path = " > ".join(x for x in (s["h2"], s["h3"]) if x)
            body = render(piece)
            text = f"{path}{' (part ' + str(j + 1) + ')' if len(pieces) > 1 else ''}\n\n{body}"
            records.append({"text": text, "section": path, "source_id": "S01",
                            "source": meta["file"], "source_sha256": digest})
    return records


# ---------------- S02: PDF, clause-aware ----------------
def build_s02():
    import pdfplumber
    meta = SOURCES["S02"]
    with pdfplumber.open(RAW / meta["file"]) as pdf:
        text = "\n".join((p.extract_text() or "") for p in pdf.pages)
    text = re.sub(r"TERMS AND CONDITIONS\nreservation\.sabahparks\.org\.my\n", "", text)
    # repair the letter-spaced clause 3 found in the Week 3 inspection
    blocks = re.split(r"\n(?=\d\. [A-Z])", "\n" + text)
    records = []
    for b in blocks:
        b = clean(b.replace("Terms and Conditions:", ""))
        if not b:
            continue
        head = b.split("\n", 1)[0]
        num = head.split(".", 1)[0]
        if num == "6":        # e-ticket delivery: not a pre-trip requirement (Week 3 inventory)
            continue
        if num == "7" and len(b) < 60:   # image-only page, no text
            continue
        if num == "3":        # letter-spaced clause: rewrite whitespace only (meaning unchanged)
            b = re.sub(r"\s+", " ", b)
            b = ("3. Other fees: conservation fee and certificate are to be paid cashless; "
                 "guide, transportation and porter fees are to be paid in cash at Kinabalu Park "
                 "on the actual day of climb.") if "CASHLESS" in b.replace(" ", "") else b
        b = re.sub(r"(?<=\S)\n(?=[a-z(])", " ", b)   # rejoin wrapped lines
        head = b.split("\n", 1)[0] if num != "3" else "3. Other fees:"
        records.append({"text": "Sabah Parks Terms and Conditions > " + head + "\n\n" + b,
                        "section": "Terms and Conditions > " + head, "source_id": "S02",
                        "source": meta["file"], "source_sha256": sha256(RAW / meta["file"])})
    return records


# ---------------- S03: poster PDF, English blocks, secondary ----------------
S03_SECTIONS = [  # (title, y_min, y_max) from the block layout of the single page
    ("Haze situation (22 July 2025)", 140, 180),
    ("Important health measures during unhealthy air quality", 180, 500),
    ("Indoor safety measures", 505, 700),
    ("When to seek immediate medical attention", 575, 720),
    ("For more info", 715, 842),
]
MALAY = re.compile(r"\b(dan|yang|untuk|semasa|jika|sila|anda|dengan|kekal|elakkan|guna|bawa|"
                   r"tutup|sentiasa|hadkan|cari|pantau|batuk|sakit|keletihan|hubungi|periksa|langkah|perlu|rawatan|"
                   r"kesihatan|pengubahsuaian|aktiviti|perkhidmatan|kecemasan|kementerian|bagi|keputusan|"
                   r"atau|lawat|klinik|berkaitan|sekatan|pembatalan|bila|dapatkan|segera)\b", re.I)


def english_part(t):
    """Poster blocks are often 'Malay text English text'; keep the English half."""
    words = t.split()
    for i in range(len(words)):
        tail = " ".join(words[i:])
        if not MALAY.search(tail) and re.match(r"[A-Z(]", words[i]) and (i == 0 or MALAY.search(" ".join(words[:i]))):
            return tail
    return "" if MALAY.search(t) else t


def build_s03():
    import pymupdf
    meta = SOURCES["S03"]
    page = pymupdf.open(RAW / meta["file"])[0]
    blocks = [(b[0], b[1], " ".join(b[4].split())) for b in page.get_text("blocks", sort=True)]
    blocks = [b for b in blocks if len(b[2]) >= 12]      # drops the curved API-gauge letters
    left = [b for b in blocks if b[0] < 250 and 580 < b[1] < 700]   # indoor column
    right = [b for b in blocks if b[0] >= 250 and 575 < b[1] < 720]  # medical column
    groups = {
        S03_SECTIONS[0][0]: [b for b in blocks if 140 <= b[1] < 180 and b[0] > 300],
        S03_SECTIONS[1][0]: [b for b in blocks if 180 <= b[1] < 500],
        S03_SECTIONS[2][0]: left,
        S03_SECTIONS[3][0]: right,
        S03_SECTIONS[4][0]: [b for b in blocks if b[1] >= 715 and ("http" in b[2] or "official" in b[2]
                                                                      or "Check before" in b[2])],
    }
    records = []
    for title, bl in groups.items():
        lines = []
        for _, _, t in bl:
            t = t.replace("🌐 Portal APIMS Malaysia: ", "")
            if t.startswith("Personal Protective Equipment"):   # column-header row of the poster
                continue
            e = english_part(t)
            if e and e.upper() != e or (e and len(e) > 40):
                lines.append(e if e.upper() != e else e.capitalize())
        body = clean("\n".join(dict.fromkeys(lines)))
        if not body:
            continue
        text = (f"Haze safety advisory (Global Environment Centre, secondary source) > {title}\n\n"
                f"{body}\n\nSecondary NGO source; check the official APIMS portal for current readings.")
        records.append({"text": text, "section": "Haze advisory > " + title, "source_id": "S03",
                        "source": meta["file"], "source_sha256": sha256(RAW / meta["file"])})
    return records


def build():
    recs = build_s01() + build_s02() + build_s03()
    counters = {}
    for r in recs:
        sid = r["source_id"]
        counters[sid] = counters.get(sid, 0) + 1
        m = SOURCES[sid]
        r.update({
            "record_id": f"{sid.lower()}-v2-{counters[sid]:04d}",
            "site": m["site"], "source_role": m["role"], "owner": m["owner"], "url": m["url"],
            "retrieved": m["retrieved"], "time_sensitive": time_sensitive(r["text"]),
            "reverify_by": REVERIFY_BY, "pipeline_version": PIPELINE_VERSION,
            "char_count": len(r["text"]),
        })
    return recs


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    recs = build()
    with open(OUT / "chunks_v2.jsonl", "w", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    manifest = {
        "pipeline_version": PIPELINE_VERSION,
        "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "output": "data/pipeline_v2/chunks_v2.jsonl",
        "output_sha256": sha256(OUT / "chunks_v2.jsonl"),
        "n_chunks": len(recs),
        "reverify_by": REVERIFY_BY,
        "sources": [{"source_id": k, "file": f"data/raw/{v['file']}", "sha256": sha256(RAW / v["file"]),
                     "url": v["url"], "owner": v["owner"], "role": v["role"], "site": v["site"],
                     "retrieved": v["retrieved"],
                     "n_chunks": sum(r["source_id"] == k for r in recs)} for k, v in SOURCES.items()],
        "processing": {
            "S01": "HTML snapshot only (PDF snapshot no longer used); chunked by h2/h3 heading; h4 kept "
                   "inside its h3; small sibling sections grouped (<450 chars); heading labels attached "
                   "to their heading; CTA/navigation links and site widgets removed; 6 tables -> Markdown "
                   "with Week 4 captions",
            "S02": "PDF text; one chunk per numbered clause; clause 6 (e-ticket delivery) excluded as "
                   "out of scope; clause 3 letter-spacing repaired; page 3 image yields no text",
            "S03": "PDF block layout; English half of each bilingual block kept; curved API-scale gauge "
                   "not extractable (excluded); labelled secondary with an APIMS pointer",
        },
    }
    with open(OUT / "manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(f"{len(recs)} chunks written to {OUT / 'chunks_v2.jsonl'}")
