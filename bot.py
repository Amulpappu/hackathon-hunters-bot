"""
Hackathon Hunters bot
---------------------
Runs on a schedule (GitHub Actions), collects hackathons from several sites,
keeps the ones in Tamil Nadu + online ones, and posts new ones to Discord
through webhooks. Then it exits. Nothing runs between schedules.
"""

import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone

import requests
from bs4 import BeautifulSoup

# ----------------------------------------------------------------- settings
IST = timezone(timedelta(hours=5, minutes=30))
STATE_FILE = os.path.join(os.path.dirname(__file__), "posted.json")
MAX_TN_PER_RUN = int(os.getenv("MAX_TN_PER_RUN", "10"))          # avoid flooding
MAX_ONLINE_PER_RUN = int(os.getenv("MAX_ONLINE_PER_RUN", "10"))  # each channel gets its own limit
KEEP_DAYS = 150  # forget posted events after this many days

# Secrets (set in GitHub -> Settings -> Secrets and variables -> Actions)
WEBHOOK_TN = os.getenv("WEBHOOK_TN", "").strip()          # #tn-hackathons channel
WEBHOOK_ONLINE = os.getenv("WEBHOOK_ONLINE", "").strip()  # #online-hackathons channel
WEBHOOK_ALERTS = os.getenv("WEBHOOK_ALERTS", "").strip()  # private #bot-alerts channel
ROLE_TN = os.getenv("ROLE_TN", "").strip()                # role ID to ping for TN events
ROLE_ONLINE = os.getenv("ROLE_ONLINE", "").strip()        # role ID to ping for online events
DRY_RUN = os.getenv("DRY_RUN", "") == "1"         # print instead of posting

HEADERS = {
    "User-Agent": "HackathonHuntersBot/1.0 (community Discord bot; runs a few times a day)",
    "Accept": "application/json, text/html;q=0.9",
}

TN_WORDS = [
    "tamil nadu", "tamilnadu", ", tn", " tn ", "chennai", "coimbatore", "madurai",
    "tiruchirappalli", "trichy", "tiruchy", "salem", "vellore", "tirunelveli",
    "erode", "tiruppur", "tirupur", "thanjavur", "kanchipuram", "kancheepuram",
    "chengalpattu", "kumbakonam", "nagercoil", "kanyakumari", "dindigul",
    "karur", "namakkal", "hosur", "krishnagiri", "dharmapuri", "sivakasi",
    "virudhunagar", "pollachi", "ooty", "udhagamandalam", "cuddalore",
    "villupuram", "pudukkottai", "thoothukudi", "tuticorin", "ramanathapuram",
    "sriperumbudur", "kattankulathur", "tambaram", "avadi", "mahabalipuram",
    "manapparai", "eachanari",
]
HACK_WORDS = ["hackathon", "hack-a-thon", "ideathon", "codeathon", "datathon",
              "buildathon", "makeathon", "designathon", "hack "]

COLORS = {"Unstop": 0x1C4980, "Devpost": 0x003E54, "Devfolio": 0x3770FF, "Knowafest": 0xE4572E}


# ----------------------------------------------------------------- helpers
def log(*a):
    print("[bot]", *a, flush=True)


def get(url, **kw):
    time.sleep(1.0)  # be polite to every site
    r = requests.get(url, headers=HEADERS, timeout=25, **kw)
    r.raise_for_status()
    return r


def is_tn(text):
    t = " " + (text or "").lower() + " "
    return any(w in t for w in TN_WORDS)


def clean(s, n=None):
    s = re.sub(r"<[^>]+>", "", str(s or ""))
    s = re.sub(r"\s+", " ", s).strip()
    if n and len(s) > n:
        s = s[: n - 1].rstrip() + "…"
    return s


def fmt_date(iso):
    """'2027-01-30T20:30:00+05:30' -> '30 Jan 2027, 8:30 PM'"""
    if not iso:
        return ""
    try:
        d = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
        if d.tzinfo:
            d = d.astimezone(IST)
        s = d.strftime("%d %b %Y")
        if d.hour or d.minute:
            s += d.strftime(", %I:%M %p").replace(" 0", " ")
        return s
    except Exception:
        return clean(iso, 40)


def deadline_passed(iso):
    try:
        d = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
        if not d.tzinfo:
            d = d.replace(tzinfo=IST)
        return d < datetime.now(IST)
    except Exception:
        return False


def og_image(url):
    """Read the poster from the page's <meta property="og:image">."""
    try:
        html = get(url).text
        soup = BeautifulSoup(html, "html.parser")
        for key in ("og:image", "twitter:image"):
            tag = soup.find("meta", attrs={"property": key}) or soup.find("meta", attrs={"name": key})
            if tag and tag.get("content", "").startswith("http"):
                return tag["content"]
    except Exception as e:
        log("og:image failed for", url, e)
    return ""


def event(**kw):
    base = dict(source="", id="", title="", url="", organiser="", mode="", location="",
                deadline="", dates="", prize="", themes="", image="", thumb="", tn=False)
    base.update(kw)
    return base


# ----------------------------------------------------------------- sources
def from_unstop(pages=6):
    out = []
    for page in range(1, pages + 1):
        url = ("https://unstop.com/api/public/opportunity/search-result"
               f"?opportunity=hackathons&page={page}&per_page=15&oppstatus=open")
        data = get(url).json().get("data", {})
        items = data.get("data", []) or []
        for it in items:
            region = (it.get("region") or "").lower()
            addr = it.get("address_with_country_logo") or {}
            loc_parts = [addr.get("address"), addr.get("city"), addr.get("state")]
            for l in it.get("locations") or []:
                if isinstance(l, dict):
                    loc_parts += [l.get("city"), l.get("state"), l.get("address")]
                else:
                    loc_parts.append(str(l))
            location = ", ".join(clean(p) for p in loc_parts if p)
            regn = it.get("regnRequirements") or {}
            deadline_iso = regn.get("end_regn_dt") or ""
            if deadline_iso and deadline_passed(deadline_iso):
                continue
            prizes = it.get("prizes") or []
            prize = ""
            total = 0
            cur = ""
            for p in prizes:
                try:
                    total += float(p.get("cash") or 0)
                    cur = p.get("currencyCode") or p.get("currency") or cur
                except Exception:
                    pass
            if total:
                sym = "₹" if (cur or "").upper() in ("INR", "") else (cur + " ")
                prize = f"{sym}{int(total):,} total"
            path = it.get("public_url") or it.get("seo_url") or ""
            link = path if path.startswith("http") else "https://unstop.com/" + path.lstrip("/")
            out.append(event(
                source="Unstop", id=f"unstop:{it.get('id')}", title=clean(it.get("title"), 200),
                url=link, organiser=clean((it.get("organisation") or {}).get("name")),
                mode="Online" if region == "online" else "Offline",
                location=location or ("Online" if region == "online" else ""),
                deadline=fmt_date(deadline_iso), dates=("Ends " + fmt_date(it.get("end_date"))) if it.get("end_date") else "",
                prize=prize, themes=", ".join(clean(w.get("name") if isinstance(w, dict) else w)
                                              for w in (it.get("workfunction") or [])[:3]),
                thumb=it.get("logoUrl2") or (it.get("organisation") or {}).get("logoUrl2") or "",
                tn=is_tn(location),
            ))
        if page >= int(data.get("last_page") or page):
            break
    return out


def from_devpost(pages=3):
    out = []
    for page in range(1, pages + 1):
        url = f"https://devpost.com/api/hackathons?status[]=upcoming&status[]=open&page={page}"
        items = get(url).json().get("hackathons", []) or []
        for it in items:
            loc = clean((it.get("displayed_location") or {}).get("location"))
            online = "online" in loc.lower()
            thumb = it.get("thumbnail_url") or ""
            if thumb.startswith("//"):
                thumb = "https:" + thumb
            out.append(event(
                source="Devpost", id=f"devpost:{it.get('id')}", title=clean(it.get("title"), 200),
                url=it.get("url") or "", organiser=clean(it.get("organization_name")),
                mode="Online" if online else "Offline", location=loc,
                deadline=clean(it.get("time_left_to_submission")),
                dates=clean(it.get("submission_period_dates")),
                prize=clean(it.get("prize_amount")),
                themes=", ".join(clean(t.get("name")) for t in (it.get("themes") or [])[:3]),
                thumb=thumb, tn=is_tn(loc),
            ))
        if not items:
            break
    return out


def from_devfolio():
    """Devfolio's search API (unofficial, may change)."""
    out = []
    r = requests.post("https://api.devfolio.co/api/search/hackathons", headers=HEADERS, timeout=25,
                      json={"type": "application_open", "from": 0, "size": 40})
    r.raise_for_status()
    hits = (r.json().get("hits") or {}).get("hits") or []
    for h in hits:
        s = h.get("_source") or {}
        slug = s.get("slug") or ""
        online = bool(s.get("is_online"))
        loc = clean(s.get("location") or s.get("city") or "")
        reg_end = (s.get("settings") or {}).get("reg_ends_at") or ""
        if reg_end and deadline_passed(reg_end):
            continue
        out.append(event(
            source="Devfolio", id=f"devfolio:{slug}", title=clean(s.get("name"), 200),
            url=f"https://{slug}.devfolio.co/" if slug else "",
            organiser=clean(s.get("tagline"), 90), mode="Online" if online else "Offline",
            location=loc or ("Online" if online else ""),
            deadline=fmt_date(reg_end),
            dates=" → ".join(x for x in [fmt_date(s.get("starts_at")), fmt_date(s.get("ends_at"))] if x),
            tn=is_tn(loc),
        ))
    return out


def from_knowafest():
    """Tamil Nadu event listing page; keeps hackathon-type events only."""
    out = []
    html = get("https://www.knowafest.com/explore/state/Tamil_Nadu").text
    soup = BeautifulSoup(html, "html.parser")
    seen = set()
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if "/event/" not in href:
            continue
        link = href if href.startswith("http") else "https://www.knowafest.com" + href
        name = clean(a.get_text(" "))
        if not name or link in seen:
            continue
        # card text (name, college, date, city) lives in the nearest container
        # climb to the smallest box that holds only this one event's links
        card = a
        while card.parent is not None:
            links = {x["href"] for x in card.parent.find_all("a", href=True) if "/event/" in x["href"]}
            if len(links) > 1:
                break
            card = card.parent
        card_text = clean(card.get_text(" "), 400)
        if not any(w in (name + " " + card_text).lower() for w in HACK_WORDS):
            continue
        seen.add(link)
        date = ""
        m = re.search(r"\b(\d{1,2}\s+[A-Z][a-z]{2}\s+\d{4})\b", card_text)
        if m:
            date = m.group(1)
        mode = "Online" if "online" in card_text.lower() else "Offline"
        city = "Tamil Nadu"
        m2 = re.search(r"([A-Z][a-z]+),\s*\d{1,2}\s+[A-Z][a-z]{2}\s+\d{4}", card_text)
        if m2 and is_tn(m2.group(1)):
            city = m2.group(1) + ", Tamil Nadu"
        out.append(event(
            source="Knowafest", id="knowafest:" + link.rstrip("/").split("/")[-1],
            title=name[:200], url=link, mode=mode, location=city,
            dates=date, tn=True,
        ))
    return out


SOURCES = [
    ("Unstop", from_unstop),
    ("Devpost", from_devpost),
    ("Devfolio", from_devfolio),
    ("Knowafest", from_knowafest),
]


# ----------------------------------------------------------------- discord
def embed_for(e):
    lines = []
    if e["organiser"]:
        lines.append(f"🏢 **{e['organiser']}**")
    where = "🌐 Online" if e["mode"] == "Online" else f"📍 {e['location'] or 'Offline'}"
    lines.append(where)
    fields = []
    if e["deadline"]:
        fields.append({"name": "⏰ Register by", "value": e["deadline"][:100], "inline": True})
    if e["dates"]:
        fields.append({"name": "📅 Dates", "value": e["dates"][:100], "inline": True})
    if e["prize"]:
        fields.append({"name": "🏆 Prizes", "value": e["prize"][:100], "inline": True})
    if e["themes"]:
        fields.append({"name": "🧩 Themes", "value": e["themes"][:200], "inline": False})
    fields.append({"name": "🔗 Register", "value": f"[Open on {e['source']}]({e['url']})", "inline": False})
    emb = {
        "title": e["title"][:256], "url": e["url"], "description": "\n".join(lines)[:4000],
        "color": COLORS.get(e["source"], 0x2ECCB0), "fields": fields,
        "footer": {"text": f"Source: {e['source']} • Hackathon Hunters"},
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    if e["image"]:
        emb["image"] = {"url": e["image"]}
    if e["thumb"]:
        emb["thumbnail"] = {"url": e["thumb"]}
    return emb


def send(webhook, embeds, role_id="", note=""):
    if not embeds:
        return
    for i in range(0, len(embeds), 10):  # Discord allows 10 embeds per message
        chunk = embeds[i:i + 10]
        content = ""
        if i == 0:
            ping = f"<@&{role_id}> " if role_id else ""
            content = f"{ping}{note}".strip()
        body = {"content": content, "embeds": chunk,
                "allowed_mentions": {"roles": [role_id] if role_id else []}}
        if DRY_RUN or not webhook:
            log("DRY RUN ->", json.dumps(body)[:600])
            continue
        r = requests.post(webhook, json=body, timeout=25)
        if r.status_code == 429:  # Discord rate limit: wait and retry once
            time.sleep(float(r.json().get("retry_after", 2)) + 0.5)
            r = requests.post(webhook, json=body, timeout=25)
        r.raise_for_status()
        time.sleep(1.2)


def redact(msg):
    """Never show webhook URLs (they work like passwords) in logs or alerts."""
    return re.sub(r"https://(?:\w+\.)?discord(?:app)?\.com/api/webhooks/\S+", "[webhook URL hidden]", str(msg))


def alert(msg):
    msg = redact(msg)
    log("ALERT:", msg)
    if WEBHOOK_ALERTS and not DRY_RUN:
        try:
            requests.post(WEBHOOK_ALERTS, json={"content": f"⚠️ {msg}"[:1900]}, timeout=20)
        except Exception:
            pass


# ----------------------------------------------------------------- state
def load_state():
    try:
        with open(STATE_FILE) as f:
            return json.load(f)
    except Exception:
        return {}


def save_state(st):
    cutoff = (datetime.now(timezone.utc) - timedelta(days=KEEP_DAYS)).isoformat()
    st = {k: v for k, v in st.items() if v >= cutoff}
    with open(STATE_FILE, "w") as f:
        json.dump(st, f, indent=1, sort_keys=True)


def norm_title(t):
    return re.sub(r"[^a-z0-9]", "", t.lower())[:60]


# ----------------------------------------------------------------- main
def main():
    state = load_state()
    found, problems = [], []
    for name, fn in SOURCES:
        try:
            items = fn()
            log(f"{name}: {len(items)} events")
            if not items:
                problems.append(f"{name} returned 0 events (site may have changed)")
            found += items
        except Exception as ex:
            problems.append(f"{name} failed: {type(ex).__name__}: {str(ex)[:150]}")

    # keep Tamil Nadu events + online events; skip already-posted ones and duplicates
    seen_titles = {v.split("|", 1)[1] for v in state.values() if "|" in v}
    new, titles_now = [], set()
    for e in found:
        if not e["url"] or not e["title"]:
            continue
        if not (e["tn"] or e["mode"] == "Online"):
            continue
        nt = norm_title(e["title"])
        if e["id"] in state or nt in seen_titles or nt in titles_now:
            continue
        titles_now.add(nt)
        new.append(e)

    # each channel gets its own limit, so Tamil Nadu events can't use up all the slots;
    # anything over the limit is posted in the next run
    new = ([e for e in new if e["tn"]][:MAX_TN_PER_RUN]
           + [e for e in new if not e["tn"]][:MAX_ONLINE_PER_RUN])
    log(f"new to post: {len(new)}")

    for e in new:
        e["image"] = og_image(e["url"])

    tn = [e for e in new if e["tn"]]
    online = [e for e in new if not e["tn"]]
    now = datetime.now(timezone.utc).isoformat()
    try:
        if tn:
            send(WEBHOOK_TN, [embed_for(e) for e in tn], ROLE_TN,
                 f"🔥 **{len(tn)} new hackathon{'s' if len(tn) > 1 else ''} in Tamil Nadu!**")
        if online:
            send(WEBHOOK_ONLINE or WEBHOOK_TN, [embed_for(e) for e in online], ROLE_ONLINE,
                 f"🌐 **{len(online)} new online hackathon{'s' if len(online) > 1 else ''}!**")
        for e in new:
            state[e["id"]] = now + "|" + norm_title(e["title"])
    except Exception as ex:
        problems.append("Posting to Discord failed: " + redact(ex) + " (check the webhook secrets have no spaces or new lines)")

    # alert about each problem at most once a day, so the alerts channel isn't spammed
    today = datetime.now(IST).strftime("%Y-%m-%d")
    fresh = []
    for p in problems:
        key = "_alert:" + today + ":" + re.sub(r"[^a-z0-9]", "", p.lower())[:40]
        if key not in state:
            state[key] = now
            fresh.append(p)
    if fresh:
        alert("Hackathon bot run had problems:\n• " + "\n• ".join(fresh))
    if not DRY_RUN:
        save_state(state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
