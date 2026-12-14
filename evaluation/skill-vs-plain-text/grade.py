"""Grade the four runs. python3 -I grade.py (from anywhere).

It rewrites each grading.json from the saved answers and the index in data/index/.
"""
import json, re, sys
from pathlib import Path
W = Path(__file__).resolve().parent
REPO = W.parents[1]
IDX = REPO / "data" / "index"

def norm(s):
    s = s.lower().replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"[\"'`«»*_]", "", s)
    return re.sub(r"\s+", " ", s).strip()

TITLES = {norm(l["title"]) for l in json.loads((IDX / "letters.json").read_text())}
corpus = " ".join(norm(json.loads(l)["text"]) for l in (IDX / "passages.jsonl").open())
MASTERS = ["Couesnongle", "Byrne", "Radcliffe", "Azpiroz", "Cador", "Timoner"]
POPES = ["Paul VI", "John Paul II", "John XXIII", "Benedict XVI", "Francis", "Honorius III", "Gregory IX", "Pius XI", "Pius XII", "Leo XIV"]
vals = json.loads((IDX / "concepts.json").read_text())["concepts"]["MagisterialQuotation"]["values"]
truth = [p for p in POPES if any(re.search(rf"Pope {re.escape(p)}\b", v) for v in vals)]

def quotes(md, numbered=False):
    src = "\n".join(l for l in md.splitlines() if re.match(r"\s*\d+[.)]\s", l)) if numbered else md
    pairs = re.findall(r'“([^“”\n]+)”|"([^"\n]+)"', src)
    found = [a or b for a, b in pairs if len(a or b) >= 25]
    found += [l.lstrip("> ").strip() for l in src.splitlines() if l.startswith(">") and len(l) > 30]
    out = []
    for q in found:
        q = re.sub(r"\[[^\]]*\]", "", q)
        frags = [f.strip(" ,.;:") for f in re.split(r"\.\.\.|…", q)]
        frags = [f for f in frags if len(f.split()) >= 4]
        if norm(q) in TITLES or any(norm(q) in t for t in TITLES):
            continue
        if frags and len(" ".join(frags).split()) >= 6:
            out.append(frags)
    return out

def check_quotes(md, numbered=False):
    qs = quotes(md, numbered)
    bad = [" … ".join(f)[:90] for f in qs if not all(norm(x) in corpus for x in f)]
    return qs, bad

def grade(case, cfg):
    run = W / case / cfg
    md = (run / "outputs" / "answer.md").read_text() if (run / "outputs" / "answer.md").is_file() else ""
    qs, bad = check_quotes(md, numbered=case == "study-quotes-for-novices")
    pages = len(re.findall(r"\b(?:p\.|pp\.|page)\s*\d+", md, re.I))
    ex = []
    if case == "study-quotes-for-novices":
        masters = [m for m in MASTERS if m in md]
        ex = [("The answer gives at least three quotations.", len(qs) >= 3, f"{len(qs)} quotations found"),
              ("Every quotation appears word for word in the letters.", bool(qs) and not bad, f"not found: {bad}" if bad else f"all {len(qs)} found"),
              ("Every quotation carries a page citation.", pages >= len(qs) and pages >= 3, f"{pages} page citations for {len(qs)} quotations"),
              ("The quotations come from at least two different Masters.", len(masters) >= 2, f"Masters named: {masters}")]
    else:
        named = [p for p in truth if re.search(rf"\b{re.escape(p)}\b", md)]
        ex = [(f"The answer names at least 7 of the {len(truth)} popes whose words the letters quote.", len(named) >= 7, f"named {len(named)}: {named}; missed {[p for p in truth if p not in named]}"),
              ("Every quotation given appears word for word in the letters.", not bad, f"not found: {bad}" if bad else f"all {len(qs)} found"),
              ("Every pope listed has a citation with a page number.", pages >= len(named), f"{pages} page citations, {len(named)} popes")]
    g = {"expectations": [{"text": t, "passed": bool(p), "evidence": e} for t, p, e in ex]}
    n = sum(e["passed"] for e in g["expectations"])
    g["summary"] = {"passed": n, "failed": len(ex) - n, "total": len(ex), "pass_rate": round(n / len(ex), 2)}
    (run / "grading.json").write_text(json.dumps(g, indent=1, ensure_ascii=False))
    return g

for case in ("study-quotes-for-novices", "popes-quoted"):
    for cfg in ("with_skill", "without_skill"):
        if (W / case / cfg / "outputs" / "answer.md").is_file():
            g = grade(case, cfg)
            print(case, cfg, g["summary"]["pass_rate"], [(e["passed"], e["evidence"][:120]) for e in g["expectations"]])
print("truth popes:", truth)
