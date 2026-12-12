#!/usr/bin/env python3
"""Pobiera nadchodzace turnieje CS2 z FACEIT i zapisuje je do tournaments.json.
Klucz API jest w zmiennej srodowiskowej FACEIT_API_KEY (na GitHubie: Secret).
Jesli plik organizatorzy.txt zawiera nazwy organizatorow (po jednej w linii),
pobiera tylko ich turnieje. Pusty plik = wszystkie nadchodzace turnieje CS2.
"""
import json, os, re, sys, time, urllib.parse, urllib.request

BASE = "https://open.faceit.com/data/v4"
KEY = os.environ.get("FACEIT_API_KEY", "").strip()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def api(path, params=None):
    url = BASE + path + ("?" + urllib.parse.urlencode(params) if params else "")
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + KEY, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def mode_of(name):
    n = (name or "").lower()
    if re.search(r"\b1\s?v\s?1\b|\bduel|\baim\b", n): return "1v1"
    if re.search(r"\b2\s?v\s?2\b|wingman", n): return "2v2"
    if re.search(r"\b3\s?v\s?3\b", n): return "3v3"
    return "5v5"


def prize_of(text):
    """Probuje wyczytac nagrode z opisu, np. '$1,000' albo '500 EUR'. Brak = None."""
    m = re.search(r"([€$£])\s?([\d][\d\s.,]*)|([\d][\d\s.,]*)\s?(EUR|USD|PLN|zł|€|\$)", text or "", re.I)
    if not m: return None, ""
    num = (m.group(2) or m.group(3) or "").strip().replace(" ", "")
    cur = (m.group(1) or m.group(4) or "").upper()
    cur = {"€": "EUR", "$": "USD", "£": "GBP", "ZŁ": "PLN"}.get(cur, cur)
    num = re.sub(r"[.,](?=\d{3}\b)", "", num).replace(",", ".")
    try: return float(num), cur
    except ValueError: return None, ""


def convert(it):
    start = it.get("championship_start")
    if not start: return None
    url = (it.get("faceit_url") or "").replace("{lang}", "en")
    prize, cur = prize_of((it.get("name") or "") + " " + (it.get("description") or ""))
    org = (it.get("organizer_data") or {}).get("name") or "FACEIT"
    return {"nazwa": it.get("name", "?"), "platforma": "FACEIT", "organizator": org,
            "tryb": mode_of(it.get("name")), "prize": prize, "waluta": cur,
            "start": start, "url": url}


def upcoming_all():
    out, offset = [], 0
    for _ in range(15):  # max 150 turniejow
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
            org = api("/organizers", {"name": n})
            oid = org.get("organizer_id")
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
    res, seen = [], set()
    for it in items:
        t = convert(it)
        if t and t["start"] > now_ms and t["url"] not in seen:
            seen.add(t["url"]); res.append(t)
    res.sort(key=lambda x: x["start"])
    with open(os.path.join(ROOT, "tournaments.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(f"Zapisano {len(res)} turniejow")


if __name__ == "__main__":
    main()
