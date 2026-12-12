#!/usr/bin/env python3
"""Pobiera nadchodzace turnieje CS2 z FACEIT i zapisuje je do tournaments.json.
Zostawia TYLKO turnieje, w ktorych jest cos do wygrania poza punktami FACEIT
(gotowka albo nagroda rzeczowa, np. skiny).
Klucz API: zmienna srodowiskowa FACEIT_API_KEY (na GitHubie: Secret).
Plik organizatorzy.txt (opcjonalnie): nazwy organizatorow, po jednej w linii.
"""
import json, os, re, sys, time, urllib.parse, urllib.request

BASE = "https://open.faceit.com/data/v4"
KEY = os.environ.get("FACEIT_API_KEY", "").strip()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_org_cache = {}

POINTS = re.compile(r"\d[\d\s.,]*\s*(?:FP|faceit\s*points?|CSCL|points?|pts)\b|\b(?:FP|faceit\s*points?)\b", re.I)
MONEY = re.compile(r"([€$£])\s?(\d[\d\s.,]*)|(\d[\d\s.,]*)\s?(EUR|USD|PLN|zł|€|\$)", re.I)
STRONG = re.compile(r"\b(skins?|skiny|knife|karambit|bayonet|gloves?|awp|ak-?47|m4a[14]|deagle|desert eagle|glock|usp|sticker|souvenir|gift ?card|voucher|cash|gotówk\w*)\b", re.I)
WEAK = re.compile(r"\b(cases?|keys?|steam)\b", re.I)
PRIZEWORD = re.compile(r"(prize|win|winner|reward|nagrod|wygr|1st|first place)", re.I)


def api(path, params=None):
    url = BASE + path + ("?" + urllib.parse.urlencode(params) if params else "")
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + KEY, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def mode_of(name, desc=""):
    n = (name or "").lower()
    if "wingman" in n or "wingman" in (desc or "")[:400].lower(): return "Wingman"
    if re.search(r"\b1\s?v\s?1\b|\bduel|\baim\b", n): return "1v1"
    if re.search(r"\b2\s?v\s?2\b|\bduo\b", n): return "2v2"
    return "5v5"


def prize_info(name, desc):
    """Zwraca (kwota, waluta, opis_rzeczowej). Punkty FACEIT sie nie licza."""
    text = POINTS.sub(" ", (name or "") + " | " + (desc or ""))
    m = MONEY.search(text)
    amount, cur = None, ""
    if m:
        num = (m.group(2) or m.group(3) or "").strip().replace(" ", "")
        c = (m.group(1) or m.group(4) or "").upper()
        cur = {"€": "EUR", "$": "USD", "£": "GBP", "ZŁ": "PLN"}.get(c, c)
        num = re.sub(r"[.,](?=\d{3}\b)", "", num).replace(",", ".")
        try:
            amount = float(num)
            if amount <= 0: amount = None
        except ValueError:
            amount = None
    item = ""
    if amount is None:
        segs = [(x, True) for x in re.split(r"[|\n.]", POINTS.sub(" ", name or ""))]
        segs += [(x, False) for x in re.split(r"[|\n.]", POINTS.sub(" ", desc or ""))]
        for seg, in_title in segs:
            pw = PRIZEWORD.search(seg)
            ok = (STRONG.search(seg) and (in_title or pw)) or (WEAK.search(seg) and pw)
            if ok:
                item = re.sub(r"\s+", " ", seg).strip(" -:*#_")[:70]
                break
    return amount, cur, item


def org_name(it):
    n = (it.get("organizer_data") or {}).get("name")
    if n: return n
    oid = it.get("organizer_id")
    if not oid: return ""
    if oid not in _org_cache:
        try: _org_cache[oid] = api(f"/organizers/{oid}").get("name", "")
        except Exception: _org_cache[oid] = ""
        time.sleep(0.2)
    return _org_cache[oid]


def convert(it):
    start = it.get("championship_start")
    if not start: return None
    amount, cur, item = prize_info(it.get("name"), it.get("description"))
    org = org_name(it)
    if org.strip().lower() == "faceit":
        item = ""  # turnieje organizowane przez sam FACEIT: tylko jesli jest kwota
    if amount is None and not item:
        return None  # same punkty FACEIT albo brak nagrody
    return {"nazwa": it.get("name", "?"), "platforma": "FACEIT", "organizator": org,
            "tryb": mode_of(it.get("name"), it.get("description")), "prize": amount, "waluta": cur, "rzeczowa": item,
            "start": start, "url": (it.get("faceit_url") or "").replace("{lang}", "en")}


def upcoming_all():
    out, offset = [], 0
    for _ in range(15):
        d = api("/championships", {"game": "cs2", "type": "upcoming", "offset": offset, "limit": 10})
        items = d.get("items") or []
        out += items
        if len(items) < 10: break
        offset += 10
        time.sleep(0.3)
    return out


def upcoming_of_organizers(names):
    out = []
    for n in names:
        try:
            oid = api("/organizers", {"name": n}).get("organizer_id")
            if not oid: continue
            d = api(f"/organizers/{oid}/championships", {"limit": 100, "sort": "-createdAt"})
            for it in d.get("items") or []:
                if (it.get("game_id") or "").lower() == "cs2" or (it.get("game_data") or {}).get("game_id") == "cs2":
                    out.append(it)
        except Exception as e:
            print(f"[uwaga] organizator '{n}': {e}", file=sys.stderr)
        time.sleep(0.3)
    return out


def main():
    if not KEY: sys.exit("Brak FACEIT_API_KEY")
    names = []
    p = os.path.join(ROOT, "organizatorzy.txt")
    if os.path.exists(p):
        names = [l.strip() for l in open(p, encoding="utf-8") if l.strip() and not l.startswith("#")]
    items = upcoming_of_organizers(names) if names else upcoming_all()
    now_ms = time.time() * 1000
    res, seen, skipped = [], set(), 0
    for it in items:
        if (it.get("championship_start") or 0) <= now_ms: continue
        t = convert(it)
        if not t: skipped += 1; continue
        if t["url"] not in seen:
            seen.add(t["url"]); res.append(t)
    res.sort(key=lambda x: x["start"])
    with open(os.path.join(ROOT, "tournaments.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    from collections import Counter
    print(f"Zapisano {len(res)} turniejow, pominieto {skipped} (tylko punkty FACEIT albo brak nagrody)")
    print("Tryby:", dict(Counter(t["tryb"] for t in res)))


if __name__ == "__main__":
    main()
