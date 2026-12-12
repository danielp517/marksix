#!/usr/bin/env python3
"""Sync latest Mark Six results from HKJC into data/draws.json.

Usage: python scripts/sync_draws.py [--file data/draws.json] [--last 40] [--mock FILE]
Exit code 0 = ok (changed or not), 1 = fetch/parse failure.
"""
import argparse, gzip, json, sys, urllib.request
from datetime import datetime, timezone, timedelta

URL = "https://info.cld.hkjc.com/graphql/base/"
HEAD = """query marksixResult($lastNDraw: Int, $startDate: String, $endDate: String, $drawType: LotteryDrawType) {
  lotteryDraws(lastNDraw: $lastNDraw, startDate: $startDate, endDate: $endDate, drawType: $drawType) {"""
POOL_SHORT = """
    lotteryPool { sell status totalInvestment jackpot unitBet estimatedPrize derivedFirstPrizeDiv
      lotteryPrizes { type winningUnit dividend } }"""
POOL_LONG = """
    lotteryPool {
      sell
      status
      totalInvestment
      jackpot
      unitBet
      estimatedPrize
      derivedFirstPrizeDiv
      lotteryPrizes {
        type
        winningUnit
        dividend
      }
    }"""
TAIL = """
    drawResult {
      drawnNo
      xDrawnNo
    }
  }
}"""
# HKJC only accepts whitelisted query texts, so try the likely website variants in turn.
QUERIES = [
    HEAD + """
    id
    year
    no
    openDate
    closeDate
    drawDate
    status
    snowballCode
    snowballName_en
    snowballName_ch""" + POOL_LONG + TAIL,
    HEAD + """
    id
    year
    no
    openDate
    closeDate
    drawDate
    status
    snowballCode
    snowballName_en
    snowballName_ch
    lotteryPool {
      sell
      status
      totalInvestment
      jackpot
      unitBet
      estimatedPrize
      derivedFirstPrizeDiv
      lotteryPrizes {
        type
        winningUnit
        dividend
        winningUnit
      }
    }""" + TAIL,
    HEAD + "\n    id year no openDate closeDate drawDate status snowballCode snowballName_en snowballName_ch" + POOL_SHORT + TAIL,
    HEAD + "\n    id year no drawDate status\n    drawResult { drawnNo xDrawnNo }\n  }\n}",
]
HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "Origin": "https://bet.hkjc.com",
    "Referer": "https://bet.hkjc.com/",
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36",
}
KEEP = 2000


_good_query = [None]


def _post(q, v):
    body = json.dumps({"operationName": "marksixResult", "query": q, "variables": v}).encode()
    req = urllib.request.Request(URL, data=body, headers=HEADERS, method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read()
    if raw[:2] == b"\x1f\x8b":              # server may gzip even without Accept-Encoding
        raw = gzip.decompress(raw)
    return json.loads(raw.decode("utf-8"))


def fetch(last=None, start=None, end=None):
    """Return payload whose data.lotteryDraws is a list (may be empty)."""
    v = {"drawType": "All"}
    if last: v["lastNDraw"] = last
    if start: v.update(startDate=start, endDate=end)
    order = QUERIES if _good_query[0] is None else [QUERIES[_good_query[0]]]
    errs = []
    for q in order:
        i = QUERIES.index(q)
        try:
            payload = _post(q, v)
        except Exception as e:
            errs.append("query#%d: %r" % (i, e)); print(errs[-1], file=sys.stderr); continue
        if isinstance((payload.get("data") or {}).get("lotteryDraws"), list):
            _good_query[0] = i
            return payload
        errs.append("query#%d: %s" % (i, json.dumps(payload)[:300])); print(errs[-1], file=sys.stderr)
    raise ValueError("all queries rejected: " + " | ".join(errs))


def fetch_range(y):
    """Fetch one calendar year, trying the date formats HKJC might expect."""
    for fmt in ("%Y%m%d", "%Y-%m-%d", "%d/%m/%Y"):
        import datetime as dt
        st, en = dt.date(y, 1, 1).strftime(fmt), dt.date(y, 12, 31).strftime(fmt)
        try:
            rows = parse(fetch(start=st, end=en))
        except ValueError:
            continue
        print("year %d ok with date format %s (%d draws)" % (y, fmt, len(rows)))
        return rows
    print("year %d: no data in any date format" % y)
    return []


def parse(payload):
    rows = (payload.get("data") or {}).get("lotteryDraws")
    if not rows:
        raise ValueError("no lotteryDraws in response: %s" % json.dumps(payload)[:500])
    out = []
    for d in rows:
        res = d.get("drawResult") or {}
        nums = res.get("drawnNo") or []
        sp = res.get("xDrawnNo")
        if len(nums) != 6 or not sp:      # not yet drawn
            continue
        code = "%s/%s" % (str(d["year"])[-2:], str(d["no"]).zfill(3))
        out.append({"draw_code": code, "date": str(d["drawDate"])[:10],
                    "numbers": sorted(int(n) for n in nums), "special": int(sp)})
    if not out:
        raise ValueError("response had no completed draws")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default="data/draws.json")
    ap.add_argument("--last", type=int, default=40)
    ap.add_argument("--mock")
    ap.add_argument("--rebuild", action="store_true",
                    help="discard existing history and re-download everything from HKJC")
    a = ap.parse_args()

    try:
        if a.mock:
            new = parse(json.load(open(a.mock)))
        elif a.rebuild:
            new = []
            for y in range(2012, datetime.now().year + 1):
                new += fetch_range(y)
            if len(new) < 100:   # date ranges unsupported: fall back to "last N draws"
                for n in (2000, 1000, 500, 200):
                    try:
                        new = parse(fetch(n)); print("lastNDraw=%d -> %d draws" % (n, len(new))); break
                    except ValueError:
                        continue
        else:
            new = parse(fetch(a.last))
    except Exception as e:
        print("SYNC FAILED:", repr(e), file=sys.stderr)
        return 1

    store = json.load(open(a.file, encoding="utf-8"))
    draws = [] if a.rebuild else store["draws"]
    have = {d["date"] for d in draws}          # key on date: draw codes in old file are unreliable
    added = [d for d in sorted(new, key=lambda x: x["date"]) if d["date"] not in have]
    if not added:
        print("Already up to date:", draws[-1]["draw_code"])
        return 0

    draws.extend(added)
    draws = draws[-KEEP:]
    for i, d in enumerate(draws, 1):
        d["index"] = i
    store.update(source="hkjc", draws=draws, total=len(draws), latest_draw=draws[-1]["draw_code"],
                 updated_at=datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds"))
    with open(a.file, "w", encoding="utf-8") as f:
        json.dump(store, f, ensure_ascii=False, indent=2)
    print("Added %d draw(s): %s" % (len(added), ", ".join(d["draw_code"] for d in added)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
