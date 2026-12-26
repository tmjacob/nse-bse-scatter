"""Collect older days as Bhavcopy CSV files: python fetch_history.py OUT_FOLDER FROM TO CACHE_FOLDER   (dates YYYY-MM-DD; needs pandas and pyarrow)

Source: TejHQ's free copy of the exchange files (github.com/tejhq/tej-bazaar): NSE series EQ, BE, BZ and BSE groups A, B, T.
Whole months come from its Hugging Face dataset, later days from its open web service. Files already in OUT_FOLDER are kept.
"""
import collections, datetime as dt, fractions, json, pathlib, sys, time, urllib.request
import pandas as pd
out, a, b, cache = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3], pathlib.Path(sys.argv[4])
HF = "https://huggingface.co/datasets/tejhq/indian-markets/resolve/main/{m}/year={y}/{m}_{y}.parquet"
API = "https://api.tejhq.dev/v1/snapshot/{m}?date={d}"
COL = dict(symbol="TckrSymb", series="SctySrs", isin="ISIN", name="FinInstrmNm", open="OpnPric", high="HghPric", low="LwPric", close="ClsPric", last="LastPric", volume="TtlTradgVol", turnover="TtlTrfVal", trades="TtlNbOfTxsExctd")


def get(url, tries=4):
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "nse-bse-scatter-build"}), timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if i == tries - 1:
                raise
        time.sleep(15)


def save(m, d, df):
    x = df[list(COL)].rename(columns=COL)
    x.insert(0, "TradDt", d), x.insert(1, "Src", m.upper()), x.insert(2, "FinInstrmTp", "STK"), x.insert(3, "FinInstrmId", "")
    x.to_csv(out / f"{m}-{d}.csv", index=False)


todo = []
for m in ("nse", "bse"):
    done = a
    for y in range(int(a[:4]), int(b[:4]) + 1):
        f = cache / f"{m}_{y}.parquet"
        if not f.exists():
            f.write_bytes(get(HF.format(m=m, y=y)))
        df = pd.read_parquet(f)
        df["date"] = df["date"].astype(str)
        for d, g in df[(df.date >= a) & (df.date <= b)].groupby("date"):
            done = max(done, d)
            if not (out / f"{m}-{d}.csv").exists():
                save(m, d, g)
    d = dt.date.fromisoformat(done)
    while (d := d + dt.timedelta(1)).isoformat() <= b:
        if not (out / f"{m}-{d}.csv").exists():
            todo.append((m, d.isoformat()))

for turn in range(12):  # the web service answers some days at once and others only after a while, so ask for the missing ones in turns
    left = []
    for m, d in todo:
        try:
            r = get(API.format(m=m, d=d), 1)
        except urllib.error.HTTPError:
            left.append((m, d))
            continue
        rows = json.loads(r)["data"] if r else []
        print(m, d, len(rows), flush=True)
        if rows:
            save(m, d, pd.DataFrame(rows))
        time.sleep(0.3)
    todo = left
    if not todo:
        break
    time.sleep(20)
print("missing:", todo)

events = []  # splits, bonus issues, demergers and rights issues from the exchanges' lists
for m in ("nse", "bse"):
    f = cache / f"actions_{m}_{b[:4]}.parquet"
    if not f.exists():
        f.write_bytes(get(f"https://huggingface.co/datasets/tejhq/indian-markets/resolve/main/actions/{m}_{b[:4]}.parquet"))
    x = pd.read_parquet(f)
    x["day"] = x["ex_date"].astype(str)
    fac, isin = collections.defaultdict(lambda: fractions.Fraction(1)), {}
    for r in x[x.day >= a].itertuples():
        k = (r.symbol, r.day)
        isin[k] = r.isin
        if r.type == "split" and r.face_value_from > 0 and r.face_value_to > 0:
            fac[k] *= fractions.Fraction(str(r.face_value_to)) / fractions.Fraction(str(r.face_value_from))
        elif r.type == "bonus" and r.ratio_num > 0 and r.ratio_den > 0:
            fac[k] *= fractions.Fraction(int(r.ratio_den), int(r.ratio_num + r.ratio_den))
        elif r.type in ("demerger", "rights"):
            events.append(dict(m=m.upper(), s=r.symbol, isin=r.isin, day=r.day, p=0, q=0, kind=r.type))
    events += [dict(m=m.upper(), s=k[0], isin=isin[k], day=k[1], p=v.numerator, q=v.denominator, kind="split") for k, v in fac.items() if v != 1]
(out / "actions.json").write_text(json.dumps(events))
print(len(events), "listed events")
