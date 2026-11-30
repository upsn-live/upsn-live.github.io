#!/usr/bin/env python3
"""Build calendar feeds (cal/<team>.ics and cal/upsn.ics) from the site's state JSON in index.html.
Run from the repo root: python3 tools/make_ics.py. Output is deterministic, so unchanged data means unchanged files."""
import json, re, os, html
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

PT = ZoneInfo("America/Los_Angeles")
PUB = "https://upsn-live.github.io/"
YT = "https://www.youtube.com/@UPSN_live"
SCHOOL = {"King's": "King's High School, Shoreline, WA", "Northwest": "The Northwest School, Seattle, WA",
          "Bush": "The Bush School, Seattle, WA", "Overlake": "The Overlake School, Redmond, WA",
          "Eastside Prep": "Eastside Preparatory School, Kirkland, WA", "Cedar Park": "Cedar Park Christian School, Bothell, WA",
          "Bear Creek": "The Bear Creek School, Redmond, WA", "Lynnwood": "Lynnwood High School, Bothell, WA",
          "Vashon Island": "Vashon Island High School, Vashon, WA", "South Whidbey": "South Whidbey High School, Langley, WA",
          "Granite Falls": "Granite Falls High School, Granite Falls, WA", "Cedarcrest": "Cedarcrest High School, Duvall, WA",
          "Highline": "Highline High School, Burien, WA", "Tyee": "Tyee High School, SeaTac, WA",
          "Summit Classical": "Summit Classical School, WA", "East Jefferson": "Chimacum High School, Chimacum, WA"}
HOMEV = {"Pumadome": "University Prep, 8000 25th Ave NE, Seattle, WA", "Shoreline AB": "Shoreline Stadium, Shoreline, WA"}

src = open("index.html", encoding="utf-8").read()
st = json.loads(re.search(r'<script id="state" type="application/json">(.*?)</script>', src, re.S).group(1))
teams = {t["id"]: t for t in st["teams"]}

def gid(g): return g["date"] + "_" + g["team"] + "_" + re.sub(r"[^a-z0-9]+", "", (g.get("opp") or "").lower())
def place(g):
    if g.get("ha") == "at": return SCHOOL.get(g["opp"], g["opp"] + " High School, WA")
    if g.get("ha") == "n":
        m = re.search(r"\bat\s+(.+)$", g.get("note") or "", re.I)
        return (SCHOOL.get(m.group(1), m.group(1) + ", WA")) if m else ""
    return HOMEV.get(teams.get(g["team"], {}).get("venue"), HOMEV["Pumadome"])
def esc(s): return re.sub(r"([,;\\])", r"\\\1", str(s)).replace("\n", "\\n")
def fold(line):
    out, b = [], line.encode("utf-8")
    while len(b) > 74:
        cut = 74
        while (b[cut] & 0xC0) == 0x80: cut -= 1
        out.append(b[:cut].decode()); b = b" " + b[cut:]
    out.append(b.decode()); return "\r\n".join(out)

def event(g):
    t = teams.get(g["team"], {"name": g["team"]})
    title = "UPrep " + t["name"] + (" at " if g.get("ha") == "at" else " vs ") + g["opp"]
    if g.get("us") not in (None, "") and g.get("them") not in (None, ""):
        title += " (" + g["us"] + "-" + g["them"] + ")"
    d = datetime.strptime(g["date"], "%Y-%m-%d")
    tm = (g.get("time") or "").strip()
    lines = ["BEGIN:VEVENT", "UID:" + gid(g) + "@upsn-live.github.io", "DTSTAMP:" + d.strftime("%Y%m%d") + "T000000Z"]
    m = re.match(r"(\d{1,2}):(\d{2})\s*([AP]M)", tm, re.I)
    if m:
        h = int(m.group(1)) % 12 + (12 if m.group(3).upper() == "PM" else 0)
        s = d.replace(hour=h, minute=int(m.group(2)), tzinfo=PT).astimezone(ZoneInfo("UTC"))
        e = s + timedelta(hours=2)
        lines += ["DTSTART:" + s.strftime("%Y%m%dT%H%M%SZ"), "DTEND:" + e.strftime("%Y%m%dT%H%M%SZ")]
    else:
        lines += ["DTSTART;VALUE=DATE:" + d.strftime("%Y%m%d"), "DTEND;VALUE=DATE:" + (d + timedelta(days=1)).strftime("%Y%m%d")]
    watch = g.get("replay") if g.get("replay") else (YT if g.get("upsn") else (g.get("nfhs") or ""))
    desc = ("Live on UPSN. " if g.get("upsn") else "") + (("Watch: " + watch + "\n") if watch else "") + "Game page: " + PUB + "#g-" + gid(g)
    lines += ["SUMMARY:" + esc(title), "DESCRIPTION:" + esc(desc), "URL:" + PUB + "#g-" + gid(g)]
    if place(g): lines.append("LOCATION:" + esc(place(g)))
    lines.append("END:VEVENT")
    return lines

def write(name, calname, games):
    body = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//UPSN//upsn-live.github.io//EN", "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
            "X-WR-CALNAME:" + esc(calname), "X-WR-TIMEZONE:America/Los_Angeles", "REFRESH-INTERVAL;VALUE=DURATION:PT6H", "X-PUBLISHED-TTL:PT6H"]
    for g in sorted(games, key=lambda g: (g["date"], g.get("time") or "")): body += event(g)
    body.append("END:VCALENDAR")
    os.makedirs("cal", exist_ok=True)
    data = "\r\n".join(fold(l) for l in body) + "\r\n"
    path = os.path.join("cal", name + ".ics")
    if not os.path.exists(path) or open(path, encoding="utf-8", newline="").read() != data:
        open(path, "w", encoding="utf-8", newline="").write(data); print("wrote", path)

for tid, t in teams.items():
    gs = [g for g in st["games"] if g["team"] == tid]
    if gs: write(tid, "UPrep " + t["name"], gs)
write("upsn", "UPSN broadcasts", [g for g in st["games"] if g.get("upsn")])
