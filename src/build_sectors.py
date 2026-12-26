"""Give every share one of the 22 market sectors: python build_sectors.py data.txt SOURCES sectors.json     (needs pandas)

SOURCES is a folder with
  nse_stock_master.csv         NSE's own industry classification      github.com/dopawire/nse-relative-strength
  stocks_by_industry.csv       the same classification, by Screener    github.com/ketul-kothari/sector-rotation-support (screener_extractor/data)
  sectors_merged.csv           industry of NSE and BSE shares          github.com/narendragd999/SMA_Screener (TICKERS/FINAL/ALL_SECTORS_MERGED.csv)
  NSI.csv, NSE.csv, BSE.csv    international industry names            github.com/JerBouma/FinanceDatabase (database/equities)
manual.csv in this folder (ISIN, sector number) wins over everything: use it for corrections.
Shares that none of the first three lists has get an estimate from the fourth, or from words in the company name, and are marked as estimates.
"""
import base64, collections, difflib, gzip, json, math, pathlib, re, sys
import pandas as pd

NAMES = ["Information Technology (IT)", "Financial Services / Banking", "Healthcare & Pharma", "Automobile & Auto Components", "Fast Moving Consumer Goods (FMCG)", "Consumer Durables",
         "Oil, Gas & Consumable Fuels", "Power / Energy", "Metals, Mining & Minerals", "Realty (Real Estate)", "Capital Goods", "Construction & Infrastructure", "Chemicals", "Telecommunication",
         "Media, Entertainment & Publication", "Consumer Services", "Textiles", "Cement & Construction Materials", "Services", "Utilities", "Forest Materials", "Diversified"]
OFFICIAL = ["information technology", "financial services", "healthcare", "automobile and auto components", "fast moving consumer goods", "consumer durables", "oil gas and consumable fuels", "power",
            "metals and mining", "realty", "capital goods", "construction", "chemicals", "telecommunication", "media entertainment and publication", "consumer services", "textiles", "construction materials",
            "services", "utilities", "forest materials", "diversified"]
norm = lambda x: re.sub("[^a-z]", "", str(x).lower().replace(" companies", "").replace("&", "and"))
IDX = {norm(n): i for i, n in enumerate(OFFICIAL)} | {"metals": 8}
MOVED = {norm(k): v for k, v in {"Coal": 8, "Commercial Vehicles": 3, "Dealers - Commercial Vehicles, Tractors, Construction Vehicles": 3, "Transport Infrastructure": 11}.items()}  # placed as in the sector list of the page's author


def sector(official, industry="", basic=""):
    for k in (norm(basic), norm(industry)):
        if k in MOVED:
            return MOVED[k]
    return IDX.get(norm(official))


data, src, out = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
raw = gzip.decompress(base64.b64decode(pathlib.Path(data).read_text()))
head = json.loads(raw[4:4 + int.from_bytes(raw[:4], "little")])
shares = [dict(m=m["id"], s=s, name=n, p=i[:7], code=c) for m in head["markets"] for s, n, i, c in zip(m["sym"], m["name"], m["isin"], m["code"])]

known = {}  # issuer (first 7 places of the ISIN) -> sector
a = pd.read_csv(src / "nse_stock_master.csv", dtype=str)
nse = {r["isin"][:7]: sector(r["sector"], r["industry"], r["basicIndustry"]) for r in a.to_dict("records") if isinstance(r["isin"], str)}
nse = {p: s for p, s in nse.items() if s is not None}
b = pd.read_csv(src / "stocks_by_industry.csv", dtype=str)
listb = {r["symbol"]: (sector(re.sub("(?<=c) (?=ation)", "", r["sector_name"]), r["industry_name"], r["basic_industry_name"]), r["company"]) for r in b.to_dict("records")}
by = collections.defaultdict(collections.Counter)
for r in a.to_dict("records"):
    if norm(r["sector"]) in IDX:
        by[norm(r["industry"])][sector(r["sector"], r["industry"])] += 1
k = pd.read_csv(src / "sectors_merged.csv", dtype=str)
listc = {}
for r in k.to_dict("records"):
    listc.setdefault(r["Symbol"], (by[norm(r["Sector"])].most_common(1)[0][0], r["Type"]))


def words(x):
    return [w for w in re.sub("[^a-z ]", " ", str(x).lower()).split() if len(w) > 2 and w not in {"ltd", "limited", "limite", "limit", "india", "the", "and", "company", "corp"}]


def alike(x, y):
    x, y = "".join(words(x)), "".join(words(y))
    return x[:4] == y[:4] or difflib.SequenceMatcher(None, x, y).ratio() > 0.6


agree = collections.Counter()
for r in shares:
    for n, L in (("b", listb), ("c", listc)):
        v = L.get(r["code"]) or (L.get(r["s"]) if r["s"] in L and alike(r["name"], L[r["s"]][1]) else None)  # a scrip code is certain, a ticker must also match by name
        if v and v[0] is not None:
            if r["p"] in nse:
                agree[n, nse[r["p"]] == v[0]] += 1
            known.setdefault(r["p"], {})[n] = v[0]
known = {p: v.get("b", v.get("c")) for p, v in known.items()} | nse
manual = pathlib.Path(__file__).with_name("manual.csv")
if manual.exists():
    known |= {r["ISIN"][:7]: int(r["sector"]) - 1 for r in pd.read_csv(manual, dtype=str).to_dict("records")}
issuers = {r["p"]: r["name"] for r in shares}
print("agreement with NSE's classification:", {n: f"{agree[n, True] / max(1, agree[n, True] + agree[n, False]):.1%} of {agree[n, True] + agree[n, False]}" for n in "bc"})

# estimates for the rest
f = pd.concat([pd.read_csv(src / f"{x}.csv", dtype=str) for x in ("NSI", "NSE", "BSE") if (src / f"{x}.csv").exists()])
f = {r["isin"][:7]: (r["industry_group"], r["industry"]) for r in f.to_dict("records") if isinstance(r["isin"], str) and isinstance(r["industry"], str)}


def model(train):
    ind, tok, tot = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter), collections.Counter()
    for p in train:
        if p in f:
            ind[f[p]][known[p]] += 1
        for w in set(words(issuers[p])):
            tok[w][known[p]] += 1
        tot[known[p]] += 1

    def guess(p):
        if p in f and sum(ind[f[p]].values()) >= 5:
            s, n = ind[f[p]].most_common(1)[0]
            if n / sum(ind[f[p]].values()) >= 0.75:
                return s
        N, best = sum(tot.values()), []
        ws = [w for w in set(words(issuers[p])) if sum(tok[w].values()) >= 4]
        if not ws:
            return None
        for s in tot:
            best.append((math.log(tot[s] / N) + sum(math.log((tok[w][s] + 0.3) / (tot[s] + 6)) for w in ws), s))
        z = max(best)[0]
        return max(best)[1] if 1 / sum(math.exp(x - z) for x, _ in best) > 0.8 else None
    return guess


have = sorted(p for p in issuers if p in known)
right = tried = 0
for fold in range(5):
    g = model([p for i, p in enumerate(have) if i % 5 != fold])
    for i, p in enumerate(have):
        if i % 5 == fold and (e := g(p)) is not None:
            tried += 1
            right += e == known[p]
print(f"estimates: right for {right / tried:.1%} of {tried} shares with a known sector ({len(have)})")
g = model(have)
est = {p: e for p in issuers if p not in known and (e := g(p)) is not None}
none = [r for r in shares if r["p"] not in known and r["p"] not in est]
out.write_text(json.dumps(dict(names=NAMES, known={p: known[p] for p in sorted(issuers) if p in known}, est=est), separators=(",", ":")))
print(sum(r["p"] in known for r in shares), "listed,", sum(r["p"] in est for r in shares), "estimated,", len(none), "without a sector, of", len(shares))
