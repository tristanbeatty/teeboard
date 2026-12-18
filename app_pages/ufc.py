import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
import html
import re
from zoneinfo import ZoneInfo
import requests
import streamlit as st


# ---------------------------------------------------------
# 1. HELPERS & SILHOUETTE GENERATOR (MAKITA TEAL)
# ---------------------------------------------------------
LOCAL_TZ = ZoneInfo("America/Chicago")
ESPN_UFC_URL = "https://site.api.espn.com/apis/site/v2/sports/mma/ufc/scoreboard"
ESPN_RANKINGS_URL = "https://site.api.espn.com/apis/site/v2/sports/mma/ufc/rankings"
UFC_RANKINGS_URL = "https://www.ufc.com/rankings"


def clean_html(raw_html: str) -> str:
    """Strip leading indentation and blank lines so Markdown renders raw HTML cleanly."""
    return "\n".join(line.strip() for line in raw_html.splitlines() if line.strip())


def esc(val) -> str:
    return html.escape(str(val or ""), quote=True)


def strip_tags(text: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", str(text or ""))).strip()


def get_now_local() -> datetime:
    try:
        return datetime.now(LOCAL_TZ)
    except Exception:
        return datetime.now()


def make_silhouette_uri(flip: bool = False) -> str:
    """Generate a Makita Teal fighter silhouette fallback."""
    transform = ' transform="translate(220,0) scale(-1,1)"' if flip else ""
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 220 220">'
        "<defs>"
        '<linearGradient id="tealFade" x1="0%" y1="0%" x2="0%" y2="100%">'
        '<stop offset="0%" stop-color="#00A8B5" stop-opacity="0.58"/>'
        '<stop offset="55%" stop-color="#006670" stop-opacity="0.46"/>'
        '<stop offset="100%" stop-color="#00383E" stop-opacity="0.0"/>'
        "</linearGradient>"
        "</defs>"
        f'<g{transform} fill="url(#tealFade)">'
        '<ellipse cx="110" cy="64" rx="35" ry="44"/>'
        '<ellipse cx="75" cy="66" rx="5" ry="10"/>'
        '<ellipse cx="145" cy="66" rx="5" ry="10"/>'
        '<path d="M88 100 Q110 115 132 100 L137 128 L83 128 Z"/>'
        '<path d="M24 220 C30 150 60 124 110 124 C160 124 190 150 196 220 Z"/>'
        "</g></svg>"
    )
    b64 = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"


SILHOUETTE_LEFT = make_silhouette_uri(flip=False)
SILHOUETTE_RIGHT = make_silhouette_uri(flip=True)


def parse_iso_dt_local(iso_str: str):
    """Parse an ISO UTC timestamp and convert it to US Central Time."""
    if not iso_str:
        return None
    try:
        cleaned = str(iso_str).strip().replace("Z", "+00:00")
        dt = datetime.fromisoformat(cleaned)
        if dt.tzinfo is None:
            return dt.replace(tzinfo=LOCAL_TZ)
        return dt.astimezone(LOCAL_TZ)
    except Exception:
        return None


def parse_iso_date(iso_str: str):
    try:
        return date.fromisoformat(str(iso_str)[:10])
    except Exception:
        return None


def fmt_time_short(dt: datetime | None) -> str:
    if not dt:
        return "TBA"
    return dt.strftime("%I:%M").lstrip("0")


def strip_time_suffix(time_str: str) -> str:
    if not time_str:
        return "TBA"
    cleaned = str(time_str).upper()
    for token in (" PM", " AM", " CST", " CDT", " EST", " EDT", " PST", " PDT", "PM", "AM"):
        cleaned = cleaned.replace(token, "")
    return cleaned.strip()


def split_fighter_name(fighter: dict) -> tuple[str, str]:
    if fighter.get("first") or fighter.get("last"):
        return str(fighter.get("first", "")).upper(), str(fighter.get("last", "")).upper()
    full = str(fighter.get("name", "TBA")).strip().upper()
    parts = full.split(" ", 1)
    if len(parts) == 2:
        return parts[0], parts[1]
    return "", parts[0]


def get_countdown_label(ev: dict, today: date) -> tuple[str, bool, bool]:
    """Return (countdown_text, is_live_now, is_fight_day)."""
    if str(ev.get("status", "")).upper() == "LIVE":
        return "LIVE NOW", True, True
    ev_date = parse_iso_date(ev.get("iso_date", ""))
    if not ev_date:
        return "SCHEDULED", False, False
    delta = (ev_date - today).days
    if delta == 0:
        return "FIGHT NIGHT", False, True
    if delta == 1:
        return "TOMORROW", False, False
    if delta > 1:
        return f"IN {delta} DAYS", False, False
    return "COMPLETED", False, False


def format_event_center_top(ev: dict) -> tuple[str, str]:
    if ev.get("event_sub"):
        return "UFC", str(ev["event_sub"]).upper()
    raw = str(ev.get("event", "UFC")).upper().strip()
    if raw.startswith("UFC "):
        return "UFC", raw[4:].strip()
    return "UFC", raw


def normalize_division_label(raw_div: str) -> str:
    cleaned = re.sub(r"\s+", " ", str(raw_div or "")).strip().upper()
    cleaned = cleaned.replace("UFC ", "").replace("MEN'S ", "").replace("MENS ", "")
    cleaned = cleaned.replace("WOMEN'S ", "W. ").replace("WOMENS ", "W. ")
    return cleaned


# ---------------------------------------------------------
# 2. LIVE UFC RANKINGS FETCHER (TOP 3 PER WEIGHT CLASS)
# ---------------------------------------------------------
def get_fallback_rankings() -> list[dict]:
    return [
        {"division": "HEAVYWEIGHT", "fighters": [("C", "CIRYL GANE"), ("#1", "TOM ASPINALL"), ("#2", "ALEX PEREIRA")]},
        {"division": "LIGHT HEAVYWEIGHT", "fighters": [("C", "CARLOS ULBERG"), ("#1", "ALEX PEREIRA"), ("#2", "MAGOMED ANKALAEV")]},
        {"division": "MIDDLEWEIGHT", "fighters": [("C", "SEAN STRICKLAND"), ("#1", "KHAMZAT CHIMAEV"), ("#2", "DRICUS DU PLESSIS")]},
        {"division": "WELTERWEIGHT", "fighters": [("C", "ISLAM MAKHACHEV"), ("#1", "CARLOS PRATES"), ("#2", "IAN MACHADO GARRY")]},
        {"division": "LIGHTWEIGHT", "fighters": [("C", "JUSTIN GAETHJE"), ("#1", "ILIA TOPURIA"), ("#2", "ARMAN TSARUKYAN")]},
        {"division": "FEATHERWEIGHT", "fighters": [("C", "ALEXANDER VOLKANOVSKI"), ("#1", "MOVSAR EVLOEV"), ("#2", "DIEGO LOPES")]},
        {"division": "BANTAMWEIGHT", "fighters": [("C", "PETR YAN"), ("#1", "MERAB DVALISHVILI"), ("#2", "SONG YADONG")]},
        {"division": "FLYWEIGHT", "fighters": [("C", "JOSHUA VAN"), ("#1", "MANEL KAPE"), ("#2", "ALEXANDRE PANTOJA")]},
        {"division": "W. BANTAMWEIGHT", "fighters": [("C", "KAYLA HARRISON"), ("#1", "JOSELYNE EDWARDS"), ("#2", "AILIN PEREZ")]},
        {"division": "W. FLYWEIGHT", "fighters": [("C", "NATALIA SILVA"), ("#1", "VALENTINA SHEVCHENKO"), ("#2", "ALEXA GRASSO")]},
        {"division": "W. STRAWWEIGHT", "fighters": [("C", "MACKENZIE DERN"), ("#1", "TATIANA SUAREZ"), ("#2", "ZHANG WEILI")]},
    ]


@st.cache_data(ttl=43200, show_spinner=False)
def fetch_ufc_top3_rankings() -> list[dict]:
    """Fetch top 3 fighters (Champion + #1 + #2) for each UFC weight class."""
    headers = {"User-Agent": "Mozilla/5.0"}

    # Attempt 1: ESPN UFC rankings endpoint
    try:
        resp = requests.get(ESPN_RANKINGS_URL, headers=headers, timeout=8)
        if resp.ok:
            data = resp.json()
            parsed = []
            for group in data.get("rankings") or []:
                raw_name = str(
                    group.get("name")
                    or group.get("shortName")
                    or group.get("headline")
                    or ""
                ).strip()
                low = raw_name.lower()
                if not raw_name or "pound" in low or "p4p" in low:
                    continue

                fighters = []
                champ = group.get("champion")
                if isinstance(champ, dict):
                    c_ath = champ.get("athlete") or champ
                    c_name = str(
                        c_ath.get("displayName")
                        or c_ath.get("fullName")
                        or c_ath.get("shortName")
                        or ""
                    ).strip().upper()
                    if c_name:
                        fighters.append(("C", c_name))

                ranks = sorted(
                    group.get("ranks") or [],
                    key=lambda r: int(r.get("current", 99)) if str(r.get("current", "")).isdigit() else 99,
                )
                for r in ranks:
                    ath = r.get("athlete") or {}
                    name = str(
                        ath.get("displayName")
                        or ath.get("fullName")
                        or ath.get("shortName")
                        or ""
                    ).strip().upper()
                    if not name:
                        continue
                    cur = r.get("current")
                    if cur == 0:
                        if not any(tag == "C" for tag, _ in fighters):
                            fighters.insert(0, ("C", name))
                    else:
                        if not any(existing_name == name for _, existing_name in fighters):
                            fighters.append((f"#{cur}", name))
                    if len(fighters) >= 3:
                        break

                if fighters:
                    parsed.append(
                        {
                            "division": normalize_division_label(raw_name),
                            "fighters": fighters[:3],
                        }
                    )

            if len(parsed) >= 5:
                return parsed
    except Exception:
        pass

    # Attempt 2: Official UFC rankings page
    try:
        resp = requests.get(UFC_RANKINGS_URL, headers=headers, timeout=8)
        if resp.ok and "view-grouping" in resp.text:
            parsed = []
            blocks = resp.text.split('class="view-grouping"')[1:]
            for blk in blocks:
                h4_match = re.search(r"<h4[^>]*>(.*?)</h4>", blk, re.DOTALL | re.IGNORECASE)
                if not h4_match:
                    continue
                div_raw = strip_tags(h4_match.group(1))
                low = div_raw.lower()
                if not div_raw or "pound" in low or "p4p" in low:
                    continue

                fighters = []
                champ_match = re.search(
                    r"<h5[^>]*>.*?<a[^>]*>(.*?)</a>",
                    blk,
                    re.DOTALL | re.IGNORECASE,
                )
                if champ_match:
                    c_name = strip_tags(champ_match.group(1)).upper()
                    if c_name:
                        fighters.append(("C", c_name))

                contender_matches = re.findall(
                    r'views-field-title[^>]*>.*?<a[^>]*>(.*?)</a>',
                    blk,
                    re.DOTALL | re.IGNORECASE,
                )
                rank_num = 1
                for raw_fighter in contender_matches:
                    f_name = strip_tags(raw_fighter).upper()
                    if f_name and not any(existing == f_name for _, existing in fighters):
                        fighters.append((f"#{rank_num}", f_name))
                        rank_num += 1
                    if len(fighters) >= 3:
                        break

                if fighters:
                    parsed.append(
                        {
                            "division": normalize_division_label(div_raw),
                            "fighters": fighters[:3],
                        }
                    )

            if len(parsed) >= 5:
                return parsed
    except Exception:
        pass

    return get_fallback_rankings()


# ---------------------------------------------------------
# 3. LIVE UFC SCHEDULE API FETCHER (CACHED FOR 6 HOURS)
# ---------------------------------------------------------
def extract_fighter_id(comp_entry: dict, ath: dict) -> str:
    raw_id = comp_entry.get("id") or ath.get("id")
    if raw_id:
        return str(raw_id).strip()
    uid = str(comp_entry.get("uid") or ath.get("uid") or "")
    match = re.search(r"~a:(\d+)", uid)
    return match.group(1) if match else ""


def parse_espn_fighter(comp_entry: dict) -> dict:
    ath = comp_entry.get("athlete") or {}
    full_name = str(
        ath.get("fullName")
        or ath.get("displayName")
        or ath.get("shortName")
        or "TBA"
    ).strip()
    parts = full_name.split(" ", 1)
    first_name = parts[0].upper() if len(parts) == 2 else ""
    last_name = parts[1].upper() if len(parts) == 2 else parts[0].upper()

    rank_val = (comp_entry.get("curatedRank") or {}).get("current")
    rank_str = f"#{rank_val}" if isinstance(rank_val, int) and 1 <= rank_val <= 15 else ""

    record_str = ""
    records = comp_entry.get("records") or []
    if records and isinstance(records, list):
        record_str = str(records[0].get("summary", "")).strip()

    headshot = ath.get("headshot") or comp_entry.get("headshot")
    img_url = ""
    if isinstance(headshot, dict):
        img_url = str(headshot.get("href", "")).strip()
    elif isinstance(headshot, str):
        img_url = headshot.strip()

    fighter_id = extract_fighter_id(comp_entry, ath)
    if not img_url and fighter_id:
        img_url = f"https://a.espncdn.com/i/headshots/mma/players/full/{fighter_id}.png"

    return {
        "id": fighter_id,
        "first": first_name,
        "last": last_name,
        "full": full_name.upper(),
        "rank": rank_str,
        "record": record_str,
        "img": img_url,
        "winner": bool(comp_entry.get("winner", False)),
    }


def check_image_exists(url: str) -> bool:
    if not url:
        return False
    try:
        r = requests.head(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=3, allow_redirects=True)
        return 200 <= r.status_code < 400
    except Exception:
        return False


def verify_hero_headshots(hero_ev: dict):
    """Verify hero and card headshot URLs in parallel so missing photos fall back cleanly."""
    fighters = [hero_ev["fighter_a"], hero_ev["fighter_b"]]
    for seg_list in (hero_ev.get("card") or {}).values():
        for bout in seg_list:
            fighters.append(bout["a"])
            fighters.append(bout["b"])

    unique_urls = list({f["img"] for f in fighters if f.get("img")})
    if not unique_urls:
        return

    valid_map = {}
    with ThreadPoolExecutor(max_workers=10) as pool:
        results = pool.map(check_image_exists, unique_urls)
        for url, is_ok in zip(unique_urls, results):
            valid_map[url] = is_ok

    for f in fighters:
        url = f.get("img", "")
        if url and not valid_map.get(url, False):
            f["img"] = ""


def classify_segment(comp: dict) -> str:
    seg = comp.get("cardSegment") or {}
    label = f"{seg.get('name', '')} {seg.get('description', '')}".lower()
    if "early" in label:
        return "EARLY"
    if "prelim" in label:
        return "PRELIMS"
    return "MAIN"


def is_title_bout(comp: dict) -> bool:
    for note in comp.get("notes") or []:
        text = f"{note.get('headline', '')} {note.get('text', '')}".lower()
        if "title" in text or "championship" in text or "belt" in text:
            return True
    desc = str((comp.get("status") or {}).get("type", {}).get("description", "")).lower()
    return "title" in desc


def extract_finish_info(comp: dict) -> tuple[str, str]:
    status = comp.get("status") or {}
    st_type = status.get("type") or {}
    period = status.get("period")
    clock = status.get("displayClock") or ""
    detail_text = ""

    details = comp.get("details") or []
    if details and isinstance(details, list):
        d_type = details[0].get("type") or {}
        detail_text = str(d_type.get("text") or d_type.get("shortText") or "").upper()

    if not detail_text:
        detail_text = str(st_type.get("shortDetail") or st_type.get("description") or "FINAL").upper()

    method = "DEC"
    if "TKO" in detail_text:
        method = "TKO"
    elif "KO" in detail_text:
        method = "KO"
    elif "SUB" in detail_text:
        method = "SUB"
    elif "SPLIT" in detail_text or "SD" in detail_text:
        method = "SD"
    elif "UNAN" in detail_text or "UD" in detail_text:
        method = "UD"
    elif "MAJ" in detail_text or "MD" in detail_text:
        method = "MD"
    elif "DQ" in detail_text:
        method = "DQ"
    elif "NC" in detail_text or "NO CONTEST" in detail_text:
        method = "NC"
    elif "DRAW" in detail_text:
        method = "DRAW"

    time_part = f"R{period} {clock}".strip() if period else clock
    return method, time_part


@st.cache_data(ttl=21600, show_spinner=False)
def fetch_live_ufc_schedule(today_iso: str):
    """Fetch upcoming and recent UFC cards from ESPN's public scoreboard feed."""
    today_dt = date.fromisoformat(today_iso)
    start_str = (today_dt - timedelta(days=3)).strftime("%Y%m%d")
    end_str = (today_dt + timedelta(days=150)).strftime("%Y%m%d")

    try:
        resp = requests.get(
            ESPN_UFC_URL,
            params={"dates": f"{start_str}-{end_str}", "limit": 50},
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=10,
        )
        resp.raise_for_status()
        raw_events = resp.json().get("events") or []
    except Exception as exc:
        return None, None, f"API fetch failed: {exc}"

    upcoming_list = []
    completed_list = []

    for ev in raw_events:
        raw_name = str(ev.get("name") or ev.get("shortName") or "UFC").strip()
        num_match = re.search(r"\bUFC\s+(\d+)\b", raw_name, re.IGNORECASE)
        if num_match:
            ev_num = num_match.group(1)
            event_title = f"UFC {ev_num}"
            event_sub = ev_num
            short_name = f"UFC {ev_num}"
            is_ppv = True
        else:
            event_title = "UFC FIGHT NIGHT"
            event_sub = "FIGHT NIGHT"
            short_name = "UFC FN"
            is_ppv = False

        venue_name = ""
        city_name = ""
        venues = ev.get("venues") or []
        if venues and isinstance(venues, list):
            v0 = venues[0] or {}
            venue_name = str(v0.get("fullName") or "").upper()
            city_name = str((v0.get("address") or {}).get("city") or "").upper()

        comps = ev.get("competitions") or []
        parsed_bouts = []
        seg_times: dict[str, list[datetime]] = {"MAIN": [], "PRELIMS": [], "EARLY": []}

        for idx, comp in enumerate(comps):
            if not venue_name and comp.get("venue"):
                cv = comp["venue"]
                venue_name = str(cv.get("fullName") or "").upper()
                city_name = str((cv.get("address") or {}).get("city") or "").upper()

            competitors = sorted(
                comp.get("competitors") or [],
                key=lambda x: x.get("order", 99),
            )
            if len(competitors) < 2:
                continue

            fa = parse_espn_fighter(competitors[0])
            fb = parse_espn_fighter(competitors[1])
            seg = classify_segment(comp)
            comp_dt = parse_iso_dt_local(comp.get("date", ""))
            if comp_dt:
                seg_times[seg].append(comp_dt)

            wt_raw = str(
                (comp.get("type") or {}).get("abbreviation")
                or (comp.get("type") or {}).get("text")
                or ""
            ).upper()
            wt_clean = wt_raw.replace(" BOUT", "").strip()
            title_flag = is_title_bout(comp)
            periods = (comp.get("format") or {}).get("regulation", {}).get("periods")
            rds_str = f"{periods} RDS" if periods else ("5 RDS" if title_flag else "3 RDS")
            method, fin_detail = extract_finish_info(comp)

            parsed_bouts.append(
                {
                    "idx": idx,
                    "seg": seg,
                    "dt": comp_dt,
                    "wt": wt_clean,
                    "title": title_flag,
                    "rds": rds_str,
                    "a": fa,
                    "b": fb,
                    "method": method,
                    "fin_detail": fin_detail,
                }
            )

        main_event_bout = None
        name_upper = raw_name.upper()
        for b in reversed(parsed_bouts):
            if (
                b["a"]["last"]
                and b["b"]["last"]
                and b["a"]["last"] in name_upper
                and b["b"]["last"] in name_upper
            ):
                main_event_bout = b
                break
        if not main_event_bout and parsed_bouts:
            main_candidates = [b for b in parsed_bouts if b["seg"] == "MAIN"]
            main_event_bout = main_candidates[-1] if main_candidates else parsed_bouts[-1]

        ev_dt = parse_iso_dt_local(ev.get("date", ""))
        main_start_dt = min(seg_times["MAIN"]) if seg_times["MAIN"] else (
            main_event_bout["dt"] if main_event_bout and main_event_bout["dt"] else ev_dt
        )
        prelim_start_dt = min(seg_times["PRELIMS"]) if seg_times["PRELIMS"] else None
        early_start_dt = min(seg_times["EARLY"]) if seg_times["EARLY"] else None

        anchor_dt = main_start_dt or ev_dt
        if not anchor_dt:
            continue
        ev_date = anchor_dt.date()

        card_groups: dict[str, list[dict]] = {"MAIN": [], "PRELIMS": [], "EARLY": []}
        for seg_key in ("MAIN", "PRELIMS", "EARLY"):
            seg_bouts = list(reversed([b for b in parsed_bouts if b["seg"] == seg_key]))
            for pos, b in enumerate(seg_bouts):
                if seg_key == "MAIN" and main_event_bout and b["idx"] == main_event_bout["idx"]:
                    continue
                if seg_key == "MAIN":
                    slot_lbl = "CO-MAIN" if pos == 1 else "MAIN CARD"
                elif seg_key == "PRELIMS":
                    slot_lbl = "FEATURED" if pos == 0 else "PRELIM"
                else:
                    slot_lbl = "EARLY PRELIM"
                card_groups[seg_key].append(
                    {
                        "slot": slot_lbl,
                        "rds": b["rds"],
                        "wt": b["wt"],
                        "title": b["title"],
                        "a": b["a"],
                        "b": b["b"],
                    }
                )

        ev_state = str((ev.get("status") or {}).get("type", {}).get("state", "pre")).lower()
        if ev_state == "in":
            status_lbl = "LIVE"
        elif ev_state == "post":
            status_lbl = "COMPLETED"
        else:
            status_lbl = "UPCOMING"

        hero_a = (
            main_event_bout["a"]
            if main_event_bout
            else {"first": "", "last": "TBA", "rank": "", "record": "", "img": ""}
        )
        hero_b = (
            main_event_bout["b"]
            if main_event_bout
            else {"first": "", "last": "TBA", "rank": "", "record": "", "img": ""}
        )

        ev_obj = {
            "id": str(ev.get("id", f"ufc-{ev_date.isoformat()}")),
            "event": event_title,
            "event_sub": event_sub,
            "short_name": short_name,
            "is_ppv": is_ppv,
            "is_title": bool(main_event_bout["title"]) if main_event_bout else False,
            "weight_class": main_event_bout["wt"] if main_event_bout else "",
            "status": status_lbl,
            "iso_date": ev_date.isoformat(),
            "weekday": ev_date.strftime("%a").upper(),
            "month": ev_date.strftime("%b").upper(),
            "day": ev_date.strftime("%d"),
            "date": f"{ev_date.strftime('%b').upper()} {ev_date.strftime('%d')}",
            "main_card_time": fmt_time_short(main_start_dt),
            "prelim_time": fmt_time_short(prelim_start_dt),
            "early_prelim_time": fmt_time_short(early_start_dt),
            "venue": venue_name or "VENUE TBA",
            "city": city_name,
            "fighter_a": hero_a,
            "fighter_b": hero_b,
            "card": card_groups,
        }

        if status_lbl == "COMPLETED":
            main_results = []
            for b in reversed([x for x in parsed_bouts if x["seg"] == "MAIN"] or parsed_bouts[-5:]):
                if b["a"]["winner"]:
                    winner, loser = b["a"]["full"], b["b"]["full"]
                elif b["b"]["winner"]:
                    winner, loser = b["b"]["full"], b["a"]["full"]
                else:
                    winner, loser = b["a"]["full"], b["b"]["full"]
                main_results.append(
                    {
                        "winner": winner,
                        "loser": loser,
                        "method": b["method"],
                        "detail": b["fin_detail"],
                        "wt": b["wt"][:10],
                        "main": bool(main_event_bout and b["idx"] == main_event_bout["idx"]),
                    }
                )
            ev_obj["results"] = main_results[:6]
            completed_list.append(ev_obj)
        else:
            upcoming_list.append(ev_obj)

    upcoming_list.sort(key=lambda x: x["iso_date"])
    completed_list.sort(key=lambda x: x["iso_date"], reverse=True)

    if upcoming_list:
        verify_hero_headshots(upcoming_list[0])

    last_ev = completed_list[0] if completed_list else None
    return upcoming_list[:5], last_ev, None


def load_demo_data(today: date):
    d1 = today + timedelta(days=9)
    d2 = today + timedelta(days=23)
    d3 = today + timedelta(days=37)
    d4 = today + timedelta(days=44)
    d5 = today + timedelta(days=58)

    def fmt_parts(d: date):
        return {
            "iso_date": d.isoformat(),
            "weekday": d.strftime("%a").upper(),
            "month": d.strftime("%b").upper(),
            "day": d.strftime("%d"),
            "date": f"{d.strftime('%b').upper()} {d.strftime('%d')}",
        }

    upcoming = [
        {
            "id": "demo-324",
            "event": "UFC 324",
            "event_sub": "324",
            "short_name": "UFC 324",
            "is_ppv": True,
            "is_title": True,
            "weight_class": "LIGHTWEIGHT",
            "status": "UPCOMING",
            **fmt_parts(d1),
            "main_card_time": "9:00",
            "prelim_time": "7:00",
            "early_prelim_time": "5:00",
            "venue": "T-MOBILE ARENA",
            "city": "LAS VEGAS",
            "fighter_a": {"first": "ALEXANDER", "last": "MERCER", "rank": "#1", "record": "26-2", "img": ""},
            "fighter_b": {"first": "MATEUS", "last": "SILVA", "rank": "#2", "record": "19-1", "img": ""},
            "card": {"MAIN": [], "PRELIMS": [], "EARLY": []},
        },
        {
            "id": "demo-fn-1",
            "event": "UFC FIGHT NIGHT",
            "event_sub": "FIGHT NIGHT",
            "short_name": "UFC FN",
            "is_ppv": False,
            "is_title": False,
            "weight_class": "WELTERWEIGHT",
            "status": "UPCOMING",
            **fmt_parts(d2),
            "main_card_time": "6:00",
            "prelim_time": "3:00",
            "early_prelim_time": "1:30",
            "venue": "UFC APEX",
            "city": "LAS VEGAS",
            "fighter_a": {"first": "GARRETT", "last": "SHAW", "rank": "#6", "record": "17-2", "img": ""},
            "fighter_b": {"first": "HECTOR", "last": "ALVAREZ", "rank": "#9", "record": "20-5", "img": ""},
        },
        {
            "id": "demo-325",
            "event": "UFC 325",
            "event_sub": "325",
            "short_name": "UFC 325",
            "is_ppv": True,
            "is_title": True,
            "weight_class": "MIDDLEWEIGHT",
            "status": "UPCOMING",
            **fmt_parts(d3),
            "main_card_time": "9:00",
            "prelim_time": "7:00",
            "early_prelim_time": "5:30",
            "venue": "QUDOS BANK ARENA",
            "city": "SYDNEY",
            "fighter_a": {"first": "CALLUM", "last": "DRAKE", "rank": "C", "record": "22-2", "img": ""},
            "fighter_b": {"first": "RAFAEL", "last": "COSTA", "rank": "#2", "record": "19-1", "img": ""},
        },
        {
            "id": "demo-fn-2",
            "event": "UFC FIGHT NIGHT",
            "event_sub": "FIGHT NIGHT",
            "short_name": "UFC FN",
            "is_ppv": False,
            "is_title": False,
            "weight_class": "BANTAMWEIGHT",
            "status": "UPCOMING",
            **fmt_parts(d4),
            "main_card_time": "8:00",
            "prelim_time": "5:00",
            "early_prelim_time": "3:30",
            "venue": "CLIMATE PLEDGE",
            "city": "SEATTLE",
            "fighter_a": {"first": "ISAAC", "last": "MONROE", "rank": "#4", "record": "18-3", "img": ""},
            "fighter_b": {"first": "TOMAS", "last": "VERA", "rank": "#7", "record": "15-2", "img": ""},
        },
        {
            "id": "demo-326",
            "event": "UFC 326",
            "event_sub": "326",
            "short_name": "UFC 326",
            "is_ppv": True,
            "is_title": True,
            "weight_class": "FEATHERWEIGHT",
            "status": "UPCOMING",
            **fmt_parts(d5),
            "main_card_time": "9:00",
            "prelim_time": "7:00",
            "early_prelim_time": "5:00",
            "venue": "T-MOBILE ARENA",
            "city": "LAS VEGAS",
            "fighter_a": {"first": "JULIAN", "last": "KNOX", "rank": "C", "record": "16-0", "img": ""},
            "fighter_b": {"first": "ADRIAN", "last": "SANTOS", "rank": "#1", "record": "24-4", "img": ""},
        },
    ]
    return upcoming, None


# ---------------------------------------------------------
# 4. LOAD LIVE DATA & RANKINGS
# ---------------------------------------------------------
now_local = get_now_local()
today = now_local.date()

live_upcoming, live_last, api_error = fetch_live_ufc_schedule(today.isoformat())
rankings_data = fetch_ufc_top3_rankings()

if live_upcoming:
    upcoming = live_upcoming
    last_event = live_last
else:
    upcoming, last_event = load_demo_data(today)

hero = upcoming[0]
future_slate = upcoming[1:5]
countdown_text, is_live_now, is_fight_day = get_countdown_label(hero, today)

show_last_event = False
if last_event:
    le_date = parse_iso_date(last_event.get("iso_date", ""))
    if le_date is not None and 0 <= (today - le_date).days <= 2:
        show_last_event = True


# ---------------------------------------------------------
# 5. MONOCHROME MAKITA TEAL HARDWARE CSS (TIGHTENED SPACING)
# ---------------------------------------------------------
st.markdown(
    clean_html(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700;800&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

        :root {
            --teal-light: #6CE2EC;
            --teal-main:  #00A8B5;
            --teal-dark:  #006670;
            --teal-deep:  #00444B;
        }

        .stApp {
            background-color: #080A0C;
        }

        .block-container {
            padding-top: 3.8rem !important;
            padding-bottom: 1.5rem !important;
            max-width: 1020px !important;
        }

        .board-stage {
            width: 100%;
            margin: 0 auto;
            font-family: 'JetBrains Mono', monospace;
            -webkit-font-smoothing: antialiased;
        }

        /* Anodized Metal Hardware Chassis */
        .chassis {
            position: relative;
            background: linear-gradient(168deg, #1E2428 0%, #13171A 48%, #0B0E10 100%);
            border: 1px solid #253036;
            border-radius: 14px;
            padding: 14px 16px 16px 16px;
            box-shadow:
                inset 0 1px 0 rgba(108, 226, 236, 0.14),
                inset 0 -1px 0 rgba(0, 0, 0, 0.92),
                0 24px 52px rgba(0, 0, 0, 0.84),
                0 6px 16px rgba(0, 0, 0, 0.6);
            margin-bottom: 20px;
        }

        .chassis.ppv-chassis {
            border-color: rgba(0, 168, 181, 0.45);
            box-shadow:
                inset 0 1px 0 rgba(108, 226, 236, 0.2),
                inset 0 -1px 0 rgba(0, 0, 0, 0.92),
                0 0 28px rgba(0, 168, 181, 0.14),
                0 24px 52px rgba(0, 0, 0, 0.86);
        }

        .screw {
            position: absolute;
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background: radial-gradient(circle at 35% 35%, #37464E 0%, #151B1F 65%, #080A0C 100%);
            box-shadow:
                inset 0 1px 1px rgba(0, 0, 0, 0.95),
                0 1px 0 rgba(108, 226, 236, 0.08);
            z-index: 8;
        }
        .screw.tl { top: 9px; left: 9px; }
        .screw.tr { top: 9px; right: 9px; }
        .screw.bl { bottom: 9px; left: 9px; }
        .screw.br { bottom: 9px; right: 9px; }

        /* Top Bezel Strip */
        .bezel-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0 12px 9px 12px;
            font-size: 0.64rem;
            letter-spacing: 0.11em;
            color: var(--teal-dark);
            text-transform: uppercase;
            text-shadow: 0 -1px 0 rgba(0, 0, 0, 0.95);
            user-select: none;
        }

        .bezel-countdown {
            color: var(--teal-main);
            font-weight: 700;
        }

        .bezel-countdown.live {
            color: #FF5A52;
        }

        .pilot-group {
            display: inline-flex;
            align-items: center;
            gap: 7px;
            color: #FF5A52;
            font-weight: 700;
        }

        .pilot-led.live {
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background: radial-gradient(circle at 35% 35%, #FF9E99 0%, #FF3B30 55%, #7F1D1D 100%);
            box-shadow: 0 0 0 2px #090C0E, 0 0 10px rgba(255, 59, 48, 0.9);
            animation: pulse-live 1.4s ease-in-out infinite;
        }

        @keyframes pulse-live {
            0%, 100% { opacity: 1; transform: scale(1); }
            50% { opacity: 0.45; transform: scale(0.92); }
        }

        /* Recessed Smooth Smoked Glass Cavity */
        .glass-cavity {
            position: relative;
            background: linear-gradient(180deg, #06090B 0%, #030506 100%);
            border-radius: 8px;
            border: 1px solid #090D10;
            box-shadow:
                inset 0 6px 20px rgba(0, 0, 0, 0.98),
                inset 0 0 0 1px rgba(108, 226, 236, 0.05),
                0 1px 0 rgba(108, 226, 236, 0.08);
            overflow: hidden;
        }

        .glass-cavity::after {
            content: "";
            position: absolute;
            inset: 0;
            background: linear-gradient(
                122deg,
                rgba(108, 226, 236, 0.035) 0%,
                rgba(108, 226, 236, 0.008) 30%,
                transparent 32%
            );
            z-index: 6;
            pointer-events: none;
        }

        .drawer-radio {
            position: absolute;
            opacity: 0;
            width: 0;
            height: 0;
            pointer-events: none;
        }

        /* -----------------------------------------------------
           HERO & MATCHING BOUT 4-COLUMN LAYOUT
           ----------------------------------------------------- */
        .hero-surface {
            position: relative;
            z-index: 3;
            padding: 18px 22px 16px 22px;
            background: radial-gradient(circle at 38% 45%, rgba(0, 168, 181, 0.07), transparent 62%);
        }

        .bout-grid {
            display: grid;
            grid-template-columns: minmax(0, 1.05fr) minmax(114px, 0.7fr) minmax(0, 1.05fr) minmax(148px, 0.82fr);
            align-items: center;
            gap: 10px;
        }

        .fighter-col {
            position: relative;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: flex-end;
            text-align: center;
            min-width: 0;
            padding-top: 84px;
        }

        .fighter-portrait {
            position: absolute;
            top: 0;
            left: 50%;
            transform: translateX(-50%);
            height: 124px;
            width: auto;
            max-width: 175px;
            object-fit: contain;
            object-position: bottom center;
            pointer-events: none;
            z-index: 1;
            -webkit-mask-image: linear-gradient(to bottom, rgba(0, 0, 0, 0.96) 58%, rgba(0, 0, 0, 0) 100%);
            mask-image: linear-gradient(to bottom, rgba(0, 0, 0, 0.96) 58%, rgba(0, 0, 0, 0) 100%);
        }

        .fighter-portrait.live-photo {
            filter: saturate(0.22) contrast(1.08) brightness(0.92) drop-shadow(0 0 8px rgba(0, 168, 181, 0.25));
            opacity: 0.86;
        }

        .fighter-text {
            position: relative;
            z-index: 2;
            width: 100%;
            min-width: 0;
        }

        .fighter-first {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            color: var(--teal-main);
            line-height: 0.98;
            margin-bottom: 0px;
            text-transform: uppercase;
            text-shadow: 0 2px 6px rgba(0, 0, 0, 0.95);
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .fighter-last {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: clamp(1.35rem, 2.5vw, 2.2rem);
            font-weight: 800;
            letter-spacing: 0.01em;
            color: var(--teal-light);
            line-height: 0.94;
            text-transform: uppercase;
            text-shadow:
                0 2px 10px rgba(0, 0, 0, 0.95),
                0 0 14px rgba(108, 226, 236, 0.25);
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .fighter-meta {
            margin-top: 3px;
            font-size: 0.72rem;
            font-weight: 600;
            letter-spacing: 0.03em;
            color: var(--teal-main);
            white-space: nowrap;
            font-variant-numeric: tabular-nums;
        }

        .fighter-rank {
            margin-right: 6px;
            color: var(--teal-main);
            font-weight: 700;
        }

        .fighter-rec {
            color: var(--teal-dark);
        }

        /* Center Event Stack */
        .center-stack {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            text-align: center;
            gap: 6px;
            padding: 2px;
            min-width: 0;
        }

        .center-brand {
            line-height: 0.9;
        }

        .brand-ufc {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: 1.32rem;
            font-weight: 800;
            letter-spacing: 0.04em;
            color: var(--teal-dark);
            text-transform: uppercase;
        }

        .brand-num {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: 1.75rem;
            font-weight: 800;
            letter-spacing: 0.015em;
            color: var(--teal-light);
            text-shadow: 0 0 12px rgba(108, 226, 236, 0.32);
            text-transform: uppercase;
        }

        .brand-num.fn-text {
            font-size: 1.12rem;
            letter-spacing: 0.03em;
            margin-top: 1px;
        }

        .center-venue {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.03em;
            line-height: 1.06;
            color: var(--teal-dark);
            text-transform: uppercase;
        }

        .center-venue strong {
            display: block;
            color: var(--teal-main);
            font-weight: 700;
        }

        .center-div {
            line-height: 0.96;
        }

        .div-wt {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: 0.84rem;
            font-weight: 700;
            letter-spacing: 0.04em;
            color: var(--teal-dark);
            text-transform: uppercase;
        }

        .div-title {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: 1.32rem;
            font-weight: 800;
            letter-spacing: 0.04em;
            color: var(--teal-light);
            text-shadow: 0 0 10px rgba(108, 226, 236, 0.3);
            text-transform: uppercase;
        }

        /* Far Right Date & Clickable Schedule Rows */
        .schedule-col {
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: flex-end;
            border-left: 1px solid #0E1B1E;
            padding-left: 15px;
            font-variant-numeric: tabular-nums;
            min-width: 0;
        }

        .hero-big-readout {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: clamp(1.8rem, 3vw, 2.5rem);
            font-weight: 800;
            line-height: 0.94;
            letter-spacing: 0.015em;
            color: var(--teal-light);
            text-shadow: 0 0 16px rgba(108, 226, 236, 0.36);
            text-transform: uppercase;
            white-space: nowrap;
            margin-bottom: 6px;
        }

        .hero-big-readout.live-now {
            color: #FF5A52;
            text-shadow: 0 0 14px rgba(255, 59, 48, 0.55);
        }

        .time-list {
            display: flex;
            flex-direction: column;
            gap: 2px;
            width: 100%;
            max-width: 162px;
        }

        .time-row {
            display: grid;
            grid-template-columns: 1fr auto 12px;
            align-items: center;
            gap: 6px;
            padding: 3px 5px;
            border-radius: 4px;
            cursor: pointer;
            user-select: none;
            -webkit-tap-highlight-color: transparent;
            transition: background-color 0.14s ease, color 0.14s ease;
        }

        .time-row:hover {
            background-color: rgba(0, 168, 181, 0.1);
        }

        .time-row.is-active {
            background-color: rgba(0, 168, 181, 0.16);
            box-shadow: inset 2px 0 0 var(--teal-light);
            color: var(--teal-light) !important;
            opacity: 1 !important;
        }

        .time-label {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: 0.95rem;
            font-weight: 700;
            letter-spacing: 0.04em;
            text-align: right;
            text-transform: uppercase;
            line-height: 1.05;
        }

        .time-val {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.84rem;
            font-weight: 600;
            letter-spacing: -0.02em;
            text-align: right;
        }

        .time-row.tier-1 { color: var(--teal-main); }
        .time-row.tier-2 { color: var(--teal-dark); }
        .time-row.tier-3 { color: var(--teal-dark); opacity: 0.72; }

        .tri {
            width: 0;
            height: 0;
            border-left: 4px solid transparent;
            border-right: 4px solid transparent;
            border-top: 5.5px solid currentColor;
            justify-self: center;
            transition: transform 0.16s ease;
        }

        .time-row.is-active .tri {
            transform: rotate(180deg);
        }

        .close-main,
        .close-prelims,
        .close-early {
            display: none;
        }

        #drawer-main:checked ~ .hero-surface .open-main { display: none; }
        #drawer-main:checked ~ .hero-surface .close-main { display: grid; }

        #drawer-prelims:checked ~ .hero-surface .open-prelims { display: none; }
        #drawer-prelims:checked ~ .hero-surface .close-prelims { display: grid; }

        #drawer-early:checked ~ .hero-surface .open-early { display: none; }
        #drawer-early:checked ~ .hero-surface .close-early { display: grid; }

        /* Expanded Dropdown Panels */
        .drawer-panel {
            display: none;
            position: relative;
            z-index: 3;
            background: #040709;
            border-top: 1px solid rgba(0, 168, 181, 0.3);
            box-shadow: inset 0 10px 22px rgba(0, 0, 0, 0.82);
        }

        #drawer-main:checked ~ .panel-main { display: block; }
        #drawer-prelims:checked ~ .panel-prelims { display: block; }
        #drawer-early:checked ~ .panel-early { display: block; }

        .drawer-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 8px 22px;
            background: rgba(0, 168, 181, 0.06);
            border-bottom: 1px solid #0E1A1E;
            font-size: 0.64rem;
            font-weight: 700;
            letter-spacing: 0.1em;
            color: var(--teal-main);
            text-transform: uppercase;
        }

        .drawer-close-btn {
            cursor: pointer;
            color: var(--teal-dark);
            padding: 2px 6px;
            border-radius: 3px;
            transition: color 0.14s ease;
        }

        .drawer-close-btn:hover {
            color: var(--teal-light);
        }

        .sub-bout-wrap {
            padding: 13px 22px 12px 22px;
            border-bottom: 1px solid #0C1619;
        }

        .sub-bout-wrap:last-child {
            border-bottom: none;
        }

        .sub-bout-wrap .fighter-col {
            padding-top: 64px;
        }

        .sub-bout-wrap .fighter-portrait {
            height: 98px;
            max-width: 145px;
        }

        .sub-bout-wrap .fighter-last {
            font-size: clamp(1.18rem, 2.1vw, 1.72rem);
        }

        .sub-slot-label {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: 1.2rem;
            font-weight: 800;
            letter-spacing: 0.03em;
            color: var(--teal-main);
            text-transform: uppercase;
            line-height: 1;
        }

        .sub-rds-label {
            margin-top: 2px;
            font-size: 0.68rem;
            font-weight: 600;
            letter-spacing: 0.07em;
            color: var(--teal-dark);
            text-transform: uppercase;
        }

        .empty-drawer {
            padding: 20px;
            text-align: center;
            font-size: 0.7rem;
            letter-spacing: 0.1em;
            color: var(--teal-dark);
            text-transform: uppercase;
        }

        /* Recessed Rankings Ticker Strip */
        .ticker-rail {
            margin-top: 12px;
            position: relative;
            background: #030506;
            border-radius: 5px;
            border: 1px solid #090D10;
            box-shadow:
                inset 0 3px 10px rgba(0, 0, 0, 0.96),
                0 1px 0 rgba(108, 226, 236, 0.07);
            padding: 7px 0;
            overflow: hidden;
            white-space: nowrap;
            -webkit-mask-image: linear-gradient(90deg, transparent 0%, black 5%, black 95%, transparent 100%);
            mask-image: linear-gradient(90deg, transparent 0%, black 5%, black 95%, transparent 100%);
        }

        .ticker-track {
            display: inline-block;
            white-space: nowrap;
            animation-name: slow-crawl;
            animation-timing-function: linear;
            animation-iteration-count: infinite;
        }

        .ticker-track:hover {
            animation-play-state: paused;
        }

        .ticker-chunk {
            display: inline-block;
            padding-right: 30px;
            font-size: 0.72rem;
            letter-spacing: 0.03em;
            color: var(--teal-dark);
        }

        .ticker-div-name {
            color: var(--teal-light);
            font-weight: 700;
            letter-spacing: 0.05em;
        }

        .ticker-rank {
            color: var(--teal-dark);
            font-weight: 700;
            margin-right: 3px;
        }

        .ticker-rank.is-champ {
            color: var(--teal-light);
        }

        .ticker-mid {
            color: var(--teal-main);
            font-weight: 600;
        }

        .ticker-slash {
            color: var(--teal-deep);
            margin: 0 8px;
        }

        .ticker-dot {
            color: var(--teal-deep);
            margin: 0 7px;
        }

        @keyframes slow-crawl {
            0% { transform: translateX(0%); }
            100% { transform: translateX(-50%); }
        }

        /* Separate Lower Chassis: Future Slate */
        .slate-row {
            position: relative;
            z-index: 3;
            display: grid;
            grid-template-columns: minmax(0, 1fr) auto;
            align-items: center;
            gap: 16px;
            padding: 12px 22px;
            border-bottom: 1px solid #0C1619;
            font-variant-numeric: tabular-nums;
            transition: background-color 0.14s ease;
        }

        .slate-row:last-child {
            border-bottom: none;
        }

        .slate-row:hover {
            background-color: rgba(0, 168, 181, 0.045);
        }

        .slate-row.ppv-row {
            background: linear-gradient(90deg, rgba(0, 168, 181, 0.08) 0%, transparent 48%);
            box-shadow: inset 3px 0 0 var(--teal-main);
        }

        .slate-center {
            min-width: 0;
        }

        .slate-matchup {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: clamp(1.2rem, 2.2vw, 1.62rem);
            font-weight: 800;
            letter-spacing: 0.01em;
            color: var(--teal-light);
            line-height: 1.02;
            text-transform: uppercase;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .slate-sep {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.44em;
            color: var(--teal-dark);
            margin: 0 6px;
            vertical-align: middle;
        }

        .slate-sub {
            font-size: 0.67rem;
            letter-spacing: 0.04em;
            color: var(--teal-dark);
            margin-top: 2px;
            text-transform: uppercase;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .slate-sub strong {
            color: var(--teal-main);
            font-weight: 700;
        }

        .slate-schedule-col {
            display: flex;
            flex-direction: column;
            align-items: flex-end;
            justify-content: center;
            text-align: right;
            border-left: 1px solid #0E1B1E;
            padding-left: 18px;
            min-width: 110px;
            white-space: nowrap;
        }

        .slate-big-date {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: clamp(1.42rem, 2.2vw, 1.82rem);
            font-weight: 800;
            line-height: 0.94;
            letter-spacing: 0.015em;
            color: var(--teal-light);
            text-transform: uppercase;
        }

        .slate-row.ppv-row .slate-big-date {
            text-shadow: 0 0 12px rgba(108, 226, 236, 0.3);
        }

        .slate-sub-time {
            margin-top: 2px;
            display: inline-flex;
            align-items: baseline;
            gap: 5px;
            color: var(--teal-main);
        }

        .slate-sub-label {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: 0.84rem;
            font-weight: 700;
            letter-spacing: 0.04em;
            color: var(--teal-dark);
            text-transform: uppercase;
        }

        .slate-sub-val {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.76rem;
            font-weight: 600;
            letter-spacing: -0.02em;
            color: var(--teal-main);
        }

        /* Slim Spoiler-Free Last Event Drawer */
        details.last-drawer {
            background: linear-gradient(168deg, #171D21 0%, #0E1215 100%);
            border: 1px solid #1E2B30;
            border-radius: 10px;
            overflow: hidden;
            box-shadow: 0 12px 28px rgba(0, 0, 0, 0.68);
        }

        details.last-drawer > summary {
            list-style: none;
            cursor: pointer;
            user-select: none;
        }

        details.last-drawer > summary::-webkit-details-marker {
            display: none;
        }

        .last-summary {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 11px 18px;
            font-size: 0.66rem;
            font-weight: 700;
            letter-spacing: 0.1em;
            color: var(--teal-dark);
            text-transform: uppercase;
        }

        .last-summary:hover {
            color: var(--teal-main);
        }

        .last-tag {
            color: var(--teal-light);
            margin-right: 8px;
        }

        .last-body {
            background: #040709;
            border-top: 1px solid #101F24;
            padding: 6px 18px 12px 18px;
        }

        .result-row {
            display: grid;
            grid-template-columns: 78px minmax(0, 1fr) auto;
            align-items: center;
            gap: 12px;
            padding: 8px 4px;
            border-bottom: 1px solid #0C1619;
        }

        .result-row:last-child {
            border-bottom: none;
        }

        .result-wt {
            font-size: 0.64rem;
            font-weight: 700;
            letter-spacing: 0.03em;
            color: var(--teal-dark);
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .result-names {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: 1.18rem;
            font-weight: 700;
            letter-spacing: 0.015em;
            text-transform: uppercase;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .res-win { color: var(--teal-light); }
        .res-def { font-family: 'JetBrains Mono', monospace; font-size: 0.54em; color: var(--teal-dark); margin: 0 5px; }
        .res-lose { color: var(--teal-dark); }

        .result-finish {
            text-align: right;
            font-size: 0.72rem;
            font-weight: 700;
            color: var(--teal-main);
            white-space: nowrap;
        }

        .result-detail {
            font-size: 0.58rem;
            color: var(--teal-dark);
            margin-top: 1px;
        }

        @media (max-width: 720px) {
            .bout-grid {
                grid-template-columns: 1fr 0.72fr 1fr;
                row-gap: 14px;
            }
            .schedule-col {
                grid-column: 1 / -1;
                border-left: none;
                border-top: 1px solid #0E1B1E;
                padding-left: 0;
                padding-top: 12px;
                flex-direction: row;
                justify-content: space-between;
                align-items: center;
            }
            .hero-big-readout {
                margin-bottom: 0;
            }
            .time-list {
                max-width: 175px;
            }
            .slate-row {
                padding: 12px 16px;
                gap: 12px;
            }
            .slate-schedule-col {
                padding-left: 14px;
                min-width: 92px;
            }
        }
        </style>
        """
    ),
    unsafe_allow_html=True,
)


# ---------------------------------------------------------
# 6. HTML BUILDERS
# ---------------------------------------------------------
def render_fighter_col(fighter: dict, flip_silhouette: bool = False) -> str:
    first, last = split_fighter_name(fighter)
    fallback_uri = SILHOUETTE_RIGHT if flip_silhouette else SILHOUETTE_LEFT
    raw_img = str(fighter.get("img") or "").strip()

    if raw_img:
        img_tag = f'<img class="fighter-portrait live-photo" src="{esc(raw_img)}" alt="" />'
    else:
        img_tag = f'<img class="fighter-portrait" src="{fallback_uri}" alt="" />'

    rank = fighter.get("rank", "")
    rec = fighter.get("record", "")

    first_html = f'<div class="fighter-first">{esc(first)}</div>' if first else ""
    rank_html = f'<span class="fighter-rank">{esc(rank)}</span>' if rank else ""
    rec_html = f'<span class="fighter-rec">{esc(rec)}</span>' if rec else ""
    meta_html = f'<div class="fighter-meta">{rank_html}{rec_html}</div>' if (rank or rec) else ""

    return f"""
    <div class="fighter-col">
        {img_tag}
        <div class="fighter-text">
            {first_html}
            <div class="fighter-last">{esc(last)}</div>
            {meta_html}
        </div>
    </div>
    """


def render_dropdown_bouts(bouts: list, section_title: str, start_time: str) -> str:
    header = f"""
    <div class="drawer-bar">
        <span>{esc(section_title)} &middot; {esc(start_time)}</span>
        <label for="drawer-none" class="drawer-close-btn">CLOSE &times;</label>
    </div>
    """
    if not bouts:
        return header + f'<div class="empty-drawer">{esc(section_title)} BOUTS TO BE ANNOUNCED</div>'

    rows = []
    for b in bouts:
        fa_html = render_fighter_col(b["a"], flip_silhouette=False)
        fb_html = render_fighter_col(b["b"], flip_silhouette=True)
        title_line = '<div class="div-title">TITLE</div>' if b.get("title") else ""
        rows.append(
            f"""
            <div class="sub-bout-wrap">
                <div class="bout-grid">
                    {fa_html}
                    <div class="center-stack">
                        <div class="center-div">
                            <div class="div-wt">{esc(b.get("wt", ""))}</div>
                            {title_line}
                        </div>
                    </div>
                    {fb_html}
                    <div class="schedule-col">
                        <div class="sub-slot-label">{esc(b.get("slot", section_title))}</div>
                        <div class="sub-rds-label">{esc(b.get("rds", "3 RDS"))}</div>
                    </div>
                </div>
            </div>
            """
        )
    return header + "".join(rows)


def build_rankings_ticker_html(divisions: list[dict]) -> tuple[str, int]:
    chunks = []
    for entry in divisions:
        div_label = esc(entry["division"])
        f_parts = []
        for rank_tag, f_name in entry["fighters"][:3]:
            r_cls = "ticker-rank is-champ" if rank_tag == "C" else "ticker-rank"
            f_parts.append(
                f'<span class="{r_cls}">{esc(rank_tag)}</span>'
                f'<span class="ticker-mid">{esc(f_name)}</span>'
            )
        fighters_joined = '<span class="ticker-dot">&middot;</span>'.join(f_parts)
        chunks.append(
            f'<span class="ticker-chunk">'
            f'<span class="ticker-div-name">{div_label}</span>'
            f'<span class="ticker-slash">/</span>'
            f'{fighters_joined}'
            f'</span>'
        )
    duration_sec = max(55, len(divisions) * 7)
    return "".join(chunks) * 2, duration_sec


# Hero pieces
brand_top, brand_sub = format_event_center_top(hero)
brand_sub_cls = "brand-num fn-text" if len(brand_sub) > 5 else "brand-num"
hero_title_line = '<div class="div-title">TITLE</div>' if hero.get("is_title") else ""

main_t = strip_time_suffix(hero.get("main_card_time", "TBA"))
prelim_t = strip_time_suffix(hero.get("prelim_time", "TBA"))
early_t = strip_time_suffix(hero.get("early_prelim_time", "TBA"))

if is_live_now:
    big_readout_cls = "hero-big-readout live-now"
    big_readout_text = "LIVE"
    main_row_time = main_t
elif is_fight_day:
    big_readout_cls = "hero-big-readout"
    big_readout_text = main_t
    main_row_time = "TODAY"
else:
    big_readout_cls = "hero-big-readout"
    big_readout_text = f'{hero["month"]} {hero["day"]}'
    main_row_time = main_t

chassis_cls = "chassis ppv-chassis" if hero.get("is_ppv") else "chassis"
bezel_cd_cls = "bezel-countdown live" if is_live_now else "bezel-countdown"
bezel_right_html = (
    '<div class="pilot-group"><span class="pilot-led live"></span><span>LIVE NOW</span></div>'
    if is_live_now
    else ""
)

hero_card = hero.get("card", {})
panel_main_html = render_dropdown_bouts(hero_card.get("MAIN", []), "MAIN CARD", main_t)
panel_prelims_html = render_dropdown_bouts(hero_card.get("PRELIMS", []), "PRELIMS", prelim_t)
panel_early_html = render_dropdown_bouts(hero_card.get("EARLY", []), "EARLY PRELIMS", early_t)

ticker_html, ticker_duration = build_rankings_ticker_html(rankings_data)

# Separate Lower Chassis: Future Slate
slate_rows = []
for ev in future_slate:
    _, la = split_fighter_name(ev["fighter_a"])
    _, lb = split_fighter_name(ev["fighter_b"])
    row_cls = "slate-row ppv-row" if ev.get("is_ppv") else "slate-row"
    t_str = strip_time_suffix(ev.get("main_card_time", ""))
    venue_parts = [p for p in (ev.get("venue", ""), ev.get("city", "")) if p]
    loc_str = " &middot; ".join(esc(p) for p in venue_parts)
    title_flag = " &middot; TITLE" if ev.get("is_title") else ""
    loc_suffix = f" &middot; {loc_str}" if loc_str else ""

    _, row_live, row_today = get_countdown_label(ev, today)
    if row_live:
        row_top_text = "LIVE"
        row_sub_label = "MAIN"
        row_sub_val = t_str
    elif row_today:
        row_top_text = t_str
        row_sub_label = "TODAY"
        row_sub_val = f'{ev["month"]} {ev["day"]}'
    else:
        row_top_text = f'{ev["month"]} {ev["day"]}'
        row_sub_label = "MAIN"
        row_sub_val = t_str

    slate_rows.append(
        f"""
        <div class="{row_cls}">
            <div class="slate-center">
                <div class="slate-matchup">{esc(la)}<span class="slate-sep">&bull;</span>{esc(lb)}</div>
                <div class="slate-sub"><strong>{esc(ev["event"])}</strong>{title_flag}{loc_suffix}</div>
            </div>
            <div class="slate-schedule-col">
                <div class="slate-big-date">{esc(row_top_text)}</div>
                <div class="slate-sub-time">
                    <span class="slate-sub-label">{esc(row_sub_label)}</span>
                    <span class="slate-sub-val">{esc(row_sub_val)}</span>
                </div>
            </div>
        </div>
        """
    )

# Optional Spoiler-Free Last Event Drawer (48h window)
last_event_html = ""
if show_last_event and last_event:
    res_rows = []
    for res in last_event.get("results", []):
        res_rows.append(
            f"""
            <div class="result-row">
                <div class="result-wt">{esc(res.get("wt", ""))}</div>
                <div class="result-names">
                    <span class="res-win">{esc(res["winner"])}</span>
                    <span class="res-def">DEF.</span>
                    <span class="res-lose">{esc(res["loser"])}</span>
                </div>
                <div class="result-finish">
                    <div>{esc(res.get("method", "FIN"))}</div>
                    <div class="result-detail">{esc(res.get("detail", ""))}</div>
                </div>
            </div>
            """
        )
    last_event_html = f"""
    <details class="last-drawer">
        <summary class="last-summary">
            <span><span class="last-tag">LAST EVENT</span>{esc(last_event["event"])} &middot; {esc(last_event["month"])} {esc(last_event["day"])}</span>
            <span>RESULTS &#9662;</span>
        </summary>
        <div class="last-body">
            {"".join(res_rows)}
        </div>
    </details>
    """

# Full Page Assembly
venue_city_html = f"<strong>{esc(hero.get('city', ''))}</strong>" if hero.get("city") else ""

full_html = f"""
<div class="board-stage">
    <div class="{chassis_cls}">
        <span class="screw tl"></span>
        <span class="screw tr"></span>
        <span class="screw bl"></span>
        <span class="screw br"></span>

        <div class="bezel-bar">
            <div class="{bezel_cd_cls}">{esc(countdown_text)}</div>
            {bezel_right_html}
        </div>

        <div class="glass-cavity">
            <input type="radio" name="hero-drawer" id="drawer-none" class="drawer-radio" checked />
            <input type="radio" name="hero-drawer" id="drawer-main" class="drawer-radio" />
            <input type="radio" name="hero-drawer" id="drawer-prelims" class="drawer-radio" />
            <input type="radio" name="hero-drawer" id="drawer-early" class="drawer-radio" />

            <div class="hero-surface">
                <div class="bout-grid">
                    {render_fighter_col(hero["fighter_a"], flip_silhouette=False)}

                    <div class="center-stack">
                        <div class="center-brand">
                            <div class="brand-ufc">{esc(brand_top)}</div>
                            <div class="{brand_sub_cls}">{esc(brand_sub)}</div>
                        </div>
                        <div class="center-venue">
                            {esc(hero.get("venue", ""))}
                            {venue_city_html}
                        </div>
                        <div class="center-div">
                            <div class="div-wt">{esc(hero.get("weight_class", ""))}</div>
                            {hero_title_line}
                        </div>
                    </div>

                    {render_fighter_col(hero["fighter_b"], flip_silhouette=True)}

                    <div class="schedule-col">
                        <div class="{big_readout_cls}">{esc(big_readout_text)}</div>
                        <div class="time-list">
                            <label for="drawer-main" class="time-row tier-1 open-main">
                                <span class="time-label">MAIN</span>
                                <span class="time-val">{esc(main_row_time)}</span>
                                <span class="tri"></span>
                            </label>
                            <label for="drawer-none" class="time-row tier-1 is-active close-main">
                                <span class="time-label">MAIN</span>
                                <span class="time-val">{esc(main_row_time)}</span>
                                <span class="tri"></span>
                            </label>

                            <label for="drawer-prelims" class="time-row tier-2 open-prelims">
                                <span class="time-label">PRELIMS</span>
                                <span class="time-val">{esc(prelim_t)}</span>
                                <span class="tri"></span>
                            </label>
                            <label for="drawer-none" class="time-row tier-2 is-active close-prelims">
                                <span class="time-label">PRELIMS</span>
                                <span class="time-val">{esc(prelim_t)}</span>
                                <span class="tri"></span>
                            </label>

                            <label for="drawer-early" class="time-row tier-3 open-early">
                                <span class="time-label">EARLY</span>
                                <span class="time-val">{esc(early_t)}</span>
                                <span class="tri"></span>
                            </label>
                            <label for="drawer-none" class="time-row tier-3 is-active close-early">
                                <span class="time-label">EARLY</span>
                                <span class="time-val">{esc(early_t)}</span>
                                <span class="tri"></span>
                            </label>
                        </div>
                    </div>
                </div>
            </div>

            <div class="drawer-panel panel-main">
                {panel_main_html}
            </div>
            <div class="drawer-panel panel-prelims">
                {panel_prelims_html}
            </div>
            <div class="drawer-panel panel-early">
                {panel_early_html}
            </div>
        </div>

        <div class="ticker-rail">
            <div class="ticker-track" style="animation-duration: {ticker_duration}s;">{ticker_html}</div>
        </div>
    </div>

    <div class="chassis">
        <span class="screw tl"></span>
        <span class="screw tr"></span>
        <span class="screw bl"></span>
        <span class="screw br"></span>

        <div class="bezel-bar">
            <div>UPCOMING SLATE</div>
        </div>

        <div class="glass-cavity">
            {"".join(slate_rows)}
        </div>
    </div>

    {last_event_html}
</div>
"""

st.markdown(clean_html(full_html), unsafe_allow_html=True)

if api_error:
    st.caption(f"Live feed unavailable ({api_error}). Displaying demo schedule.")
