"""Pack daily exchange files into one compressed block for the page.

Usage: python build_data.py FOLDER_WITH_CSV_FILES data.txt [last N days]

FOLDER holds the official "UDiFF Common Bhavcopy" CSV files of the two exchanges, any file names,
and optionally actions.json, the list of splits, bonus issues, demergers and rights issues that fetch_history.py writes.
Only shares are kept: the ISIN of an Indian share has the security type 01 in places 8 and 9.
"""
import base64, collections, csv, datetime as dt, gzip, json, pathlib, re, sys

SHARE = re.compile(r"^IN[E9].{4}01")
ATTR = ["c", "o", "h", "l", "p", "v", "t", "n"]  # close, open, high, low, last price, volume, turnover, trades


def num(x):
    try:
        return float(x)
    except ValueError:
        return None


def read(folder):
    seen = {}
    for f in sorted(pathlib.Path(folder).glob("*.csv")):
        with open(f, newline="", encoding="utf-8-sig") as fh:
            for r in csv.DictReader(fh):
                if r.get("FinInstrmTp") != "STK" or not SHARE.match(r["ISIN"]) or r["SctySrs"] == "BL":
                    continue
                c, v = num(r["ClsPric"]), num(r["TtlTradgVol"])
                if not c or not v:
                    continue
                key = (r["Src"], r["TradDt"], r["ISIN"], r["TckrSymb"], r["SctySrs"])
                o, h, l, p = (num(r[k]) or c for k in ("OpnPric", "HghPric", "LwPric", "LastPric"))
                seen[key] = dict(m=r["Src"], d=r["TradDt"], code=r["FinInstrmId"], isin=r["ISIN"], s=r["TckrSymb"].strip(), g=r["SctySrs"].strip(),
                                 name=" ".join(r["FinInstrmNm"].split()), c=c, o=o, h=h, l=l, p=p, v=v, t=num(r["TtlTrfVal"]) or 0, n=num(r["TtlNbOfTxsExctd"]) or 0)
    return seen.values()


def link(rows):
    """One record per share: a new ticker or a new ISIN continues the same share."""
    shares, by = [], {}
    for r in sorted(rows, key=lambda r: (r["d"], -r["v"])):
        keys = [("isin", r["isin"]), ("s", r["s"])] + ([("code", r["code"])] if r["m"] == "BSE" and r["code"] else [])
        near = lambda e: (dt.date.fromisoformat(r["d"]) - dt.date.fromisoformat(e["last"]["d"])).days <= 30  # a ticker seen again later may be another company
        e = next((by[k] for k in keys if k in by and (k[0] == "isin" or r["d"] not in by[k]["days"]) and (k[0] != "s" or near(by[k]))), None)
        if e is None:
            e = {"days": {}}
            shares.append(e)
        if r["d"] in e["days"]:
            continue
        e["days"][r["d"]] = r
        e["last"] = r
        for k in keys:
            by[k] = e
    return shares


def varint(out, x):
    while x > 127:
        out.append(x & 127 | 128)
        x >>= 7
    out.append(x)


zig = lambda x: 2 * x if x >= 0 else -2 * x - 1


def pack(rows, last=None, actions=()):
    rows = list(rows)
    days = sorted({r["d"] for r in rows})[-(last or 10**6):]
    rows = [r for r in rows if r["d"] >= days[0]]
    small = [r["d"] for r in rows if r["g"][0] in "SXM"]  # SME and smaller-company groups, missing from the older days
    head, blob = {"days": days, "wide": min(small, default=days[0]), "markets": []}, bytearray()
    for m in ("NSE", "BSE"):
        shares = sorted(link([r for r in rows if r["m"] == m]), key=lambda e: e["last"]["s"])
        st = collections.OrderedDict((a, bytearray()) for a in ["on"] + ATTR)
        for e in shares:
            pc = 0
            for d in days:
                r = e["days"].get(d)
                st["on"].append(1 if r else 0)
                if not r:
                    continue
                c = round(r["c"] * 100)
                varint(st["c"], zig(c - pc))
                pc = c
                for a in "ohlp":
                    varint(st[a], zig(round(r[a] * 100) - c))
                varint(st["v"], int(r["v"]))
                varint(st["t"], zig(round((r["t"] / r["v"] / r["c"] - 1) * 1e5)))  # average price against the close
                varint(st["n"], int(r["n"]))
        L = [e["last"] for e in shares]
        ev = [[i, a["day"], a["p"], a["q"], a["kind"]] for i, e in enumerate(shares) for a in sorted(actions, key=lambda a: a["day"])
              if a["m"] == m and a["day"] > days[0] and any(a["s"] == r["s"] or a["isin"] == r["isin"] for r in e["days"].values())]
        for e in shares:  # the newest file that names the scrip code
            e["code"] = next((r["code"] for d, r in sorted(e["days"].items(), reverse=True) if r["code"]), "")
        head["markets"].append({"id": m, "sym": [r["s"] for r in L], "name": [r["name"] for r in L], "isin": [r["isin"] for r in L],
                                "group": [r["g"] for r in L], "code": [e["code"] for e in shares], "ev": ev, "len": {a: len(b) for a, b in st.items()}})
        for b in st.values():
            blob += b
        print(m, len(shares), "shares,", len(ev), "listed events,", len(days), "days", days[0], "to", days[-1])
    j = json.dumps(head, separators=(",", ":"), ensure_ascii=False).encode()
    return gzip.compress(len(j).to_bytes(4, "little") + j + bytes(blob), 9, mtime=0)


if __name__ == "__main__":
    acts = pathlib.Path(sys.argv[1]) / "actions.json"
    z = pack(read(sys.argv[1]), int(sys.argv[3]) if len(sys.argv) > 3 else None, json.loads(acts.read_text()) if acts.exists() else ())
    pathlib.Path(sys.argv[2]).write_text(base64.b64encode(z).decode())
    print(f"{len(z) / 1e6:.2f} MB compressed")
