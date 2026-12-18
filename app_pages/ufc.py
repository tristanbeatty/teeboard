import base64
from datetime import date, datetime, timedelta
import json
from pathlib import Path
from zoneinfo import ZoneInfo
import streamlit as st


# ---------------------------------------------------------
# 1. HELPERS & SILHOUETTE GENERATOR (MAKITA TEAL)
# ---------------------------------------------------------
def clean_html(html: str) -> str:
    """Strip leading indentation and blank lines so Markdown renders raw HTML cleanly."""
    return "\n".join(line.strip() for line in html.splitlines() if line.strip())


def get_now_local() -> datetime:
    try:
        return datetime.now(ZoneInfo("America/Chicago"))
    except Exception:
        return datetime.now()


def make_silhouette_uri(flip: bool = False) -> str:
    """Generate a Makita Teal fighter silhouette that fades cleanly into dark glass."""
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


def parse_iso_date(iso_str: str):
    try:
        return date.fromisoformat(str(iso_str)[:10])
    except Exception:
        return None


def split_fighter_name(fighter: dict) -> tuple[str, str]:
    """Return (first_name, last_name) for stacked display."""
    if fighter.get("first") or fighter.get("last"):
        return str(fighter.get("first", "")).upper(), str(fighter.get("last", "")).upper()
    full = str(fighter.get("name", "TBA")).strip().upper()
    parts = full.split(" ", 1)
    if len(parts) == 2:
        return parts[0], parts[1]
    return "", parts[0]


def strip_time_suffix(time_str: str) -> str:
    """Keep only HH:MM without AM/PM or timezone."""
    if not time_str:
        return "TBA"
    cleaned = str(time_str).upper()
    for token in (" PM", " AM", " CST", " CDT", " EST", " EDT", " PST", " PDT", "PM", "AM"):
        cleaned = cleaned.replace(token, "")
    return cleaned.strip()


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
    """Return top two lines for the center stack: ('UFC', '324') or ('UFC', 'FIGHT NIGHT')."""
    if ev.get("event_sub"):
        return "UFC", str(ev["event_sub"]).upper()
    raw = str(ev.get("event", "UFC")).upper().strip()
    if raw.startswith("UFC "):
        return "UFC", raw[4:].strip()
    return "UFC", raw


# ---------------------------------------------------------
# 2. DATA LOADER (LIVE JSON OR STRUCTURED DEMO)
# ---------------------------------------------------------
def load_board_data(today: date):
    data_path = Path("data/ufc_upcoming.json")
    if data_path.exists():
        try:
            payload = json.loads(data_path.read_text(encoding="utf-8"))
            if isinstance(payload, dict) and payload.get("upcoming"):
                return (
                    payload["upcoming"][:5],
                    payload.get("last_event"),
                    payload.get("ticker", []),
                    payload.get("last_synced", "AUTO"),
                    True,
                )
        except Exception:
            pass

    d1 = today + timedelta(days=9)
    d2 = today + timedelta(days=23)
    d3 = today + timedelta(days=37)
    d4 = today + timedelta(days=44)
    d5 = today + timedelta(days=58)
    d_last = today - timedelta(days=1)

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
            "id": "ufc-324",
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
            "card": {
                "MAIN": [
                    {
                        "slot": "CO-MAIN",
                        "rds": "3 RDS",
                        "wt": "WELTERWEIGHT",
                        "title": False,
                        "a": {"first": "MARCUS", "last": "VANCE", "rank": "#3", "record": "18-2", "img": ""},
                        "b": {"first": "DARIUS", "last": "COLE", "rank": "#5", "record": "21-4", "img": ""},
                    },
                    {
                        "slot": "MAIN CARD",
                        "rds": "3 RDS",
                        "wt": "FEATHERWEIGHT",
                        "title": False,
                        "a": {"first": "LUCAS", "last": "REYES", "rank": "#6", "record": "16-1", "img": ""},
                        "b": {"first": "DEVON", "last": "BROOKS", "rank": "#8", "record": "19-5", "img": ""},
                    },
                    {
                        "slot": "MAIN CARD",
                        "rds": "3 RDS",
                        "wt": "MIDDLEWEIGHT",
                        "title": False,
                        "a": {"first": "ROMAN", "last": "VOLK", "rank": "#9", "record": "14-2", "img": ""},
                        "b": {"first": "JORDAN", "last": "PRICE", "rank": "#11", "record": "17-4", "img": ""},
                    },
                    {
                        "slot": "MAIN CARD",
                        "rds": "3 RDS",
                        "wt": "BANTAMWEIGHT",
                        "title": False,
                        "a": {"first": "NATHAN", "last": "CRUZ", "rank": "#12", "record": "13-1", "img": ""},
                        "b": {"first": "ELI", "last": "NAVARRO", "rank": "NR", "record": "12-2", "img": ""},
                    },
                ],
                "PRELIMS": [
                    {
                        "slot": "FEATURED",
                        "rds": "3 RDS",
                        "wt": "LIGHTWEIGHT",
                        "title": False,
                        "a": {"first": "GRANT", "last": "HOLLOWAY", "rank": "#14", "record": "16-4", "img": ""},
                        "b": {"first": "CARLOS", "last": "MENDEZ", "rank": "NR", "record": "11-2", "img": ""},
                    },
                    {
                        "slot": "PRELIM",
                        "rds": "3 RDS",
                        "wt": "FLYWEIGHT",
                        "title": False,
                        "a": {"first": "KENJI", "last": "SATO", "rank": "NR", "record": "10-1", "img": ""},
                        "b": {"first": "TYLER", "last": "GRANT", "rank": "NR", "record": "12-3", "img": ""},
                    },
                    {
                        "slot": "PRELIM",
                        "rds": "3 RDS",
                        "wt": "LIGHT HEAVY",
                        "title": False,
                        "a": {"first": "VIKTOR", "last": "NOVAK", "rank": "NR", "record": "9-0", "img": ""},
                        "b": {"first": "DANTE", "last": "MORALES", "rank": "NR", "record": "14-4", "img": ""},
                    },
                ],
                "EARLY": [
                    {
                        "slot": "EARLY PRELIM",
                        "rds": "3 RDS",
                        "wt": "WELTERWEIGHT",
                        "title": False,
                        "a": {"first": "OWEN", "last": "REID", "rank": "NR", "record": "8-1", "img": ""},
                        "b": {"first": "SAMIR", "last": "HASSAN", "rank": "NR", "record": "7-1", "img": ""},
                    },
                    {
                        "slot": "EARLY PRELIM",
                        "rds": "3 RDS",
                        "wt": "BANTAMWEIGHT",
                        "title": False,
                        "a": {"first": "DIEGO", "last": "ORTIZ", "rank": "NR", "record": "6-0", "img": ""},
                        "b": {"first": "COLE", "last": "BENNETT", "rank": "NR", "record": "9-2", "img": ""},
                    },
                ],
            },
        },
        {
            "id": "ufc-fn-vegas",
            "event": "UFC FIGHT NIGHT",
            "event_sub": "FIGHT NIGHT",
            "short_name": "UFC FN",
            "is_ppv": False,
            "is_title": False,
            "weight_class": "WELTERWEIGHT",
            "status": "SCHEDULED",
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
            "id": "ufc-325",
            "event": "UFC 325",
            "event_sub": "325",
            "short_name": "UFC 325",
            "is_ppv": True,
            "is_title": True,
            "weight_class": "MIDDLEWEIGHT",
            "status": "SCHEDULED",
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
            "id": "ufc-fn-seattle",
            "event": "UFC FIGHT NIGHT",
            "event_sub": "FIGHT NIGHT",
            "short_name": "UFC FN",
            "is_ppv": False,
            "is_title": False,
            "weight_class": "BANTAMWEIGHT",
            "status": "SCHEDULED",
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
            "id": "ufc-326",
            "event": "UFC 326",
            "event_sub": "326",
            "short_name": "UFC 326",
            "is_ppv": True,
            "is_title": True,
            "weight_class": "FEATHERWEIGHT",
            "status": "SCHEDULED",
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

    last_event = {
        "id": "ufc-last",
        "event": "UFC FIGHT NIGHT",
        "short_name": "UFC TAMPA",
        **fmt_parts(d_last),
        "venue": "AMALIE ARENA",
        "city": "TAMPA",
        "results": [
            {"winner": "MALIK FOSTER", "loser": "BRENDAN KANE", "method": "TKO", "detail": "R3 2:18", "wt": "170 LB", "main": True},
            {"winner": "SERGIO DIAZ", "loser": "NOLAN PIERCE", "method": "SUB", "detail": "R2 4:05", "wt": "155 LB", "main": False},
            {"winner": "CALEB ROSS", "loser": "EMIL KOVACS", "method": "UD", "detail": "R3 5:00", "wt": "145 LB", "main": False},
            {"winner": "TREVOR HAYES", "loser": "FELIPE LIMA", "method": "KO", "detail": "R1 1:34", "wt": "185 LB", "main": False},
        ],
    }

    return upcoming[:5], last_event, [], "DEMO", False


# ---------------------------------------------------------
# 3. LOAD DATA & COMPUTE STATE
# ---------------------------------------------------------
now_local = get_now_local()
today = now_local.date()
upcoming, last_event, custom_ticker, last_synced, is_live_feed = load_board_data(today)

hero = upcoming[0]
future_slate = upcoming[1:5]
countdown_text, is_live_now, is_fight_day = get_countdown_label(hero, today)

show_last_event = False
if last_event:
    le_date = parse_iso_date(last_event.get("iso_date", ""))
    if le_date is not None and 0 <= (today - le_date).days <= 2:
        show_last_event = True


# ---------------------------------------------------------
# 4. MONOCHROME MAKITA TEAL HARDWARE CSS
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
            padding-top: 1.2rem !important;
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
            padding: 15px 17px 17px 17px;
            box-shadow:
                inset 0 1px 0 rgba(108, 226, 236, 0.14),
                inset 0 -1px 0 rgba(0, 0, 0, 0.92),
                0 24px 52px rgba(0, 0, 0, 0.84),
                0 6px 16px rgba(0, 0, 0, 0.6);
            margin-bottom: 22px;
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
        .screw.tl { top: 10px; left: 10px; }
        .screw.tr { top: 10px; right: 10px; }
        .screw.bl { bottom: 10px; left: 10px; }
        .screw.br { bottom: 10px; right: 10px; }

        /* Top Bezel Strip (Holds Countdown & Pilot LED cleanly off the glass) */
        .bezel-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0 14px 10px 14px;
            font-size: 0.65rem;
            letter-spacing: 0.18em;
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
            gap: 8px;
            color: var(--teal-dark);
        }

        .pilot-led {
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background: radial-gradient(circle at 35% 35%, var(--teal-light) 0%, var(--teal-main) 55%, var(--teal-deep) 100%);
            box-shadow: 0 0 0 2px #090C0E, 0 0 8px rgba(0, 168, 181, 0.75);
        }

        .pilot-led.live {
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

        /* Hidden Radio State Controllers for Exclusive Dropdowns */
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
            padding: 20px 24px 18px 24px;
            background: radial-gradient(circle at 38% 45%, rgba(0, 168, 181, 0.07), transparent 62%);
        }

        .bout-grid {
            display: grid;
            grid-template-columns: minmax(0, 1.05fr) minmax(118px, 0.72fr) minmax(0, 1.05fr) minmax(156px, 0.85fr);
            align-items: center;
            gap: 12px;
        }

        /* Fighter Column (Silhouette Behind, Stacked Name Overlapping Lower Chest, Rank/Record Below) */
        .fighter-col {
            position: relative;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: flex-end;
            text-align: center;
            min-width: 0;
            padding-top: 86px;
        }

        .fighter-portrait {
            position: absolute;
            top: 0;
            left: 50%;
            transform: translateX(-50%);
            height: 126px;
            width: auto;
            pointer-events: none;
            z-index: 1;
            -webkit-mask-image: linear-gradient(to bottom, rgba(0, 0, 0, 0.95) 55%, rgba(0, 0, 0, 0) 100%);
            mask-image: linear-gradient(to bottom, rgba(0, 0, 0, 0.95) 55%, rgba(0, 0, 0, 0) 100%);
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
            letter-spacing: 0.14em;
            color: var(--teal-main);
            line-height: 1;
            margin-bottom: 1px;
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
            letter-spacing: 0.03em;
            color: var(--teal-light);
            line-height: 0.98;
            text-transform: uppercase;
            text-shadow:
                0 2px 10px rgba(0, 0, 0, 0.95),
                0 0 14px rgba(108, 226, 236, 0.25);
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .fighter-meta {
            margin-top: 5px;
            font-size: 0.74rem;
            font-weight: 600;
            letter-spacing: 0.1em;
            color: var(--teal-main);
            white-space: nowrap;
            font-variant-numeric: tabular-nums;
        }

        .fighter-rank {
            margin-right: 10px;
            color: var(--teal-main);
            font-weight: 700;
        }

        .fighter-rec {
            color: var(--teal-dark);
        }

        /* Center Event Stack Between Portraits */
        .center-stack {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            text-align: center;
            gap: 10px;
            padding: 4px 2px;
            min-width: 0;
        }

        .center-brand {
            line-height: 0.95;
        }

        .brand-ufc {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: 1.35rem;
            font-weight: 800;
            letter-spacing: 0.08em;
            color: var(--teal-dark);
            text-transform: uppercase;
        }

        .brand-num {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: 1.75rem;
            font-weight: 800;
            letter-spacing: 0.04em;
            color: var(--teal-light);
            text-shadow: 0 0 12px rgba(108, 226, 236, 0.32);
            text-transform: uppercase;
        }

        .brand-num.fn-text {
            font-size: 1.15rem;
            letter-spacing: 0.06em;
            margin-top: 2px;
        }

        .center-venue {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: 0.8rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            line-height: 1.15;
            color: var(--teal-dark);
            text-transform: uppercase;
        }

        .center-venue strong {
            display: block;
            color: var(--teal-main);
            font-weight: 700;
        }

        .center-div {
            line-height: 1.05;
        }

        .div-wt {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: 0.85rem;
            font-weight: 700;
            letter-spacing: 0.1em;
            color: var(--teal-dark);
            text-transform: uppercase;
        }

        .div-title {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: 1.35rem;
            font-weight: 800;
            letter-spacing: 0.08em;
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
            padding-left: 18px;
            font-variant-numeric: tabular-nums;
            min-width: 0;
        }

        .hero-big-readout {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: clamp(1.8rem, 3vw, 2.55rem);
            font-weight: 800;
            line-height: 0.98;
            letter-spacing: 0.04em;
            color: var(--teal-light);
            text-shadow: 0 0 16px rgba(108, 226, 236, 0.36);
            text-transform: uppercase;
            white-space: nowrap;
            margin-bottom: 10px;
        }

        .hero-big-readout.live-now {
            color: #FF5A52;
            text-shadow: 0 0 14px rgba(255, 59, 48, 0.55);
        }

        .time-list {
            display: flex;
            flex-direction: column;
            gap: 4px;
            width: 100%;
            max-width: 172px;
        }

        .time-row {
            display: grid;
            grid-template-columns: 1fr auto 14px;
            align-items: center;
            gap: 8px;
            padding: 4px 6px;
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
        }

        .time-label {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: 0.96rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-align: right;
            text-transform: uppercase;
        }

        .time-val {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.86rem;
            font-weight: 600;
            letter-spacing: 0.02em;
            text-align: right;
        }

        /* Stepped 3-tier brightness matching the sketch */
        .time-row.tier-1 { color: var(--teal-main); }
        .time-row.tier-2 { color: var(--teal-dark); }
        .time-row.tier-3 { color: var(--teal-dark); opacity: 0.72; }

        .time-row.is-active {
            color: var(--teal-light) !important;
            opacity: 1 !important;
        }

        /* Clean Solid Down/Up Triangles */
        .tri {
            width: 0;
            height: 0;
            border-left: 4.5px solid transparent;
            border-right: 4.5px solid transparent;
            border-top: 6px solid currentColor;
            justify-self: center;
            transition: transform 0.16s ease;
        }

        .time-row.is-active .tri {
            transform: rotate(180deg);
        }

        /* Exclusive Open/Close Label Toggle Rules */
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

        /* -----------------------------------------------------
           EXPANDED DROPDOWN PANELS (MATCHING HERO LAYOUT)
           ----------------------------------------------------- */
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
            padding: 9px 24px;
            background: rgba(0, 168, 181, 0.06);
            border-bottom: 1px solid #0E1A1E;
            font-size: 0.65rem;
            font-weight: 700;
            letter-spacing: 0.18em;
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
            padding: 16px 24px 14px 24px;
            border-bottom: 1px solid #0C1619;
        }

        .sub-bout-wrap:last-child {
            border-bottom: none;
        }

        /* Slightly tighter portrait height on dropdown rows while keeping exact 4-col alignment */
        .sub-bout-wrap .fighter-col {
            padding-top: 66px;
        }

        .sub-bout-wrap .fighter-portrait {
            height: 100px;
            opacity: 0.85;
        }

        .sub-bout-wrap .fighter-last {
            font-size: clamp(1.18rem, 2.1vw, 1.75rem);
        }

        .sub-slot-label {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: 1.25rem;
            font-weight: 800;
            letter-spacing: 0.06em;
            color: var(--teal-main);
            text-transform: uppercase;
            line-height: 1.05;
        }

        .sub-rds-label {
            margin-top: 3px;
            font-size: 0.72rem;
            font-weight: 600;
            letter-spacing: 0.14em;
            color: var(--teal-dark);
            text-transform: uppercase;
        }

        .empty-drawer {
            padding: 24px;
            text-align: center;
            font-size: 0.72rem;
            letter-spacing: 0.16em;
            color: var(--teal-dark);
            text-transform: uppercase;
        }

        /* Recessed Ticker Strip at Bottom of Hero Chassis */
        .ticker-rail {
            margin-top: 14px;
            position: relative;
            background: #030506;
            border-radius: 5px;
            border: 1px solid #090D10;
            box-shadow:
                inset 0 3px 10px rgba(0, 0, 0, 0.96),
                0 1px 0 rgba(108, 226, 236, 0.07);
            padding: 8px 0;
            overflow: hidden;
            white-space: nowrap;
            -webkit-mask-image: linear-gradient(90deg, transparent 0%, black 6%, black 94%, transparent 100%);
            mask-image: linear-gradient(90deg, transparent 0%, black 6%, black 94%, transparent 100%);
        }

        .ticker-track {
            display: inline-block;
            white-space: nowrap;
            animation: slow-crawl 38s linear infinite;
        }

        .ticker-track:hover {
            animation-play-state: paused;
        }

        .ticker-chunk {
            display: inline-block;
            padding-right: 44px;
            font-size: 0.74rem;
            letter-spacing: 0.1em;
            color: var(--teal-dark);
        }

        .ticker-chunk strong {
            color: var(--teal-light);
            font-weight: 700;
        }

        .ticker-mid {
            color: var(--teal-main);
        }

        .ticker-div {
            color: var(--teal-deep);
            margin: 0 11px;
        }

        @keyframes slow-crawl {
            0% { transform: translateX(0%); }
            100% { transform: translateX(-50%); }
        }

        /* Separate Lower Chassis: Future Slate (3-Shade Makita Teal) */
        .slate-row {
            position: relative;
            z-index: 3;
            display: grid;
            grid-template-columns: 74px minmax(0, 1fr) auto;
            align-items: center;
            gap: 18px;
            padding: 14px 24px;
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

        .date-tile {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            background: #070C0E;
            border: 1px solid #122328;
            border-radius: 5px;
            padding: 6px 5px;
            box-shadow: inset 0 2px 6px rgba(0, 0, 0, 0.88);
            line-height: 1.08;
        }

        .slate-row.ppv-row .date-tile {
            border-color: rgba(0, 168, 181, 0.45);
        }

        .date-mo {
            font-size: 0.62rem;
            letter-spacing: 0.16em;
            color: var(--teal-main);
            font-weight: 700;
        }

        .date-num {
            font-size: 1.18rem;
            font-weight: 700;
            color: var(--teal-light);
            margin-top: 2px;
        }

        .slate-center {
            min-width: 0;
        }

        .slate-matchup {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: clamp(1.1rem, 2vw, 1.5rem);
            font-weight: 800;
            letter-spacing: 0.03em;
            color: var(--teal-light);
            line-height: 1.08;
            text-transform: uppercase;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .slate-sep {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.46em;
            color: var(--teal-dark);
            margin: 0 9px;
            vertical-align: middle;
        }

        .slate-sub {
            font-size: 0.68rem;
            letter-spacing: 0.1em;
            color: var(--teal-dark);
            margin-top: 3px;
            text-transform: uppercase;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .slate-sub strong {
            color: var(--teal-main);
            font-weight: 700;
        }

        .slate-time-col {
            text-align: right;
            white-space: nowrap;
        }

        .slate-time {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: 1.25rem;
            font-weight: 700;
            letter-spacing: 0.04em;
            color: var(--teal-main);
        }

        .slate-row.ppv-row .slate-time {
            color: var(--teal-light);
            text-shadow: 0 0 10px rgba(108, 226, 236, 0.25);
        }

        .slate-wk {
            font-size: 0.62rem;
            letter-spacing: 0.12em;
            color: var(--teal-dark);
            margin-top: 1px;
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
            padding: 12px 20px;
            font-size: 0.68rem;
            font-weight: 700;
            letter-spacing: 0.16em;
            color: var(--teal-dark);
            text-transform: uppercase;
        }

        .last-summary:hover {
            color: var(--teal-main);
        }

        .last-tag {
            color: var(--teal-light);
            margin-right: 10px;
        }

        .last-body {
            background: #040709;
            border-top: 1px solid #101F24;
            padding: 8px 20px 14px 20px;
        }

        .result-row {
            display: grid;
            grid-template-columns: 70px minmax(0, 1fr) auto;
            align-items: center;
            gap: 14px;
            padding: 9px 4px;
            border-bottom: 1px solid #0C1619;
        }

        .result-row:last-child {
            border-bottom: none;
        }

        .result-wt {
            font-size: 0.68rem;
            font-weight: 700;
            color: var(--teal-dark);
        }

        .result-names {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: 1.2rem;
            font-weight: 700;
            letter-spacing: 0.03em;
            text-transform: uppercase;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .res-win { color: var(--teal-light); }
        .res-def { font-family: 'JetBrains Mono', monospace; font-size: 0.55em; color: var(--teal-dark); margin: 0 7px; }
        .res-lose { color: var(--teal-dark); }

        .result-finish {
            text-align: right;
            font-size: 0.74rem;
            font-weight: 700;
            color: var(--teal-main);
            white-space: nowrap;
        }

        .result-detail {
            font-size: 0.6rem;
            color: var(--teal-dark);
            margin-top: 1px;
        }

        @media (max-width: 720px) {
            .bout-grid {
                grid-template-columns: 1fr 0.72fr 1fr;
                row-gap: 16px;
            }
            .schedule-col {
                grid-column: 1 / -1;
                border-left: none;
                border-top: 1px solid #0E1B1E;
                padding-left: 0;
                padding-top: 14px;
                flex-direction: row;
                justify-content: space-between;
                align-items: center;
            }
            .hero-big-readout {
                margin-bottom: 0;
            }
            .time-list {
                max-width: 185px;
            }
        }
        </style>
        """
    ),
    unsafe_allow_html=True,
)


# ---------------------------------------------------------
# 5. HTML BUILDERS
# ---------------------------------------------------------
def render_fighter_col(fighter: dict, flip_silhouette: bool = False) -> str:
    first, last = split_fighter_name(fighter)
    img_src = fighter.get("img") or (SILHOUETTE_RIGHT if flip_silhouette else SILHOUETTE_LEFT)
    rank = fighter.get("rank", "")
    rec = fighter.get("record", "")

    first_html = f'<div class="fighter-first">{first}</div>' if first else ""
    rank_html = f'<span class="fighter-rank">{rank}</span>' if rank else ""
    rec_html = f'<span class="fighter-rec">{rec}</span>' if rec else ""
    meta_html = f'<div class="fighter-meta">{rank_html}{rec_html}</div>' if (rank or rec) else ""

    return f"""
    <div class="fighter-col">
        <img class="fighter-portrait" src="{img_src}" alt="" />
        <div class="fighter-text">
            {first_html}
            <div class="fighter-last">{last}</div>
            {meta_html}
        </div>
    </div>
    """


def render_dropdown_bouts(bouts: list, section_title: str, start_time: str) -> str:
    header = f"""
    <div class="drawer-bar">
        <span>{section_title} &middot; {start_time}</span>
        <label for="drawer-none" class="drawer-close-btn">CLOSE &times;</label>
    </div>
    """
    if not bouts:
        return header + f'<div class="empty-drawer">{section_title} BOUTS TO BE ANNOUNCED</div>'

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
                            <div class="div-wt">{b.get("wt", "")}</div>
                            {title_line}
                        </div>
                    </div>
                    {fb_html}
                    <div class="schedule-col">
                        <div class="sub-slot-label">{b.get("slot", section_title)}</div>
                        <div class="sub-rds-label">{b.get("rds", "3 RDS")}</div>
                    </div>
                </div>
            </div>
            """
        )
    return header + "".join(rows)


def build_ticker_html(events_list: list, custom_items: list) -> str:
    chunks = []
    if custom_items:
        for item in custom_items:
            chunks.append(
                f'<span class="ticker-chunk"><strong>{item.get("tag", "UFC")}</strong>'
                f'<span class="ticker-div">/</span><span class="ticker-mid">{item.get("text", "")}</span></span>'
            )
    else:
        for ev in events_list:
            _, last_a = split_fighter_name(ev["fighter_a"])
            _, last_b = split_fighter_name(ev["fighter_b"])
            t_main = strip_time_suffix(ev.get("main_card_time", ""))
            chunks.append(
                f'<span class="ticker-chunk">'
                f'<strong>{ev["short_name"]}</strong>'
                f'<span class="ticker-div">/</span>'
                f'<span class="ticker-mid">{last_a} &bull; {last_b}</span>'
                f'<span class="ticker-div">/</span>'
                f'{ev["month"]} {ev["day"]} &middot; {t_main}'
                f'</span>'
            )
    return "".join(chunks) * 2


# Hero pieces
brand_top, brand_sub = format_event_center_top(hero)
brand_sub_cls = "brand-num fn-text" if len(brand_sub) > 5 else "brand-num"
hero_title_line = '<div class="div-title">TITLE</div>' if hero.get("is_title") else ""

main_t = strip_time_suffix(hero.get("main_card_time", "TBA"))
prelim_t = strip_time_suffix(hero.get("prelim_time", "TBA"))
early_t = strip_time_suffix(hero.get("early_prelim_time", "TBA"))

# Swap Date and Main Card Time automatically on Fight Day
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
pilot_cls = "pilot-led live" if is_live_now else "pilot-led"
pilot_label = "LIVE NOW" if is_live_now else ("LIVE FEED" if is_live_feed else "DEMO FEED")
bezel_cd_cls = "bezel-countdown live" if is_live_now else "bezel-countdown"

hero_card = hero.get("card", {})
panel_main_html = render_dropdown_bouts(hero_card.get("MAIN", []), "MAIN CARD", main_t)
panel_prelims_html = render_dropdown_bouts(hero_card.get("PRELIMS", []), "PRELIMS", prelim_t)
panel_early_html = render_dropdown_bouts(hero_card.get("EARLY", []), "EARLY PRELIMS", early_t)

ticker_html = build_ticker_html(upcoming, custom_ticker)

# Separate Lower Chassis: Future Bouts Slate
slate_rows = []
for ev in future_slate:
    _, la = split_fighter_name(ev["fighter_a"])
    _, lb = split_fighter_name(ev["fighter_b"])
    row_cls = "slate-row ppv-row" if ev.get("is_ppv") else "slate-row"
    t_str = strip_time_suffix(ev.get("main_card_time", ""))
    loc_str = f'{ev.get("venue", "")} &middot; {ev.get("city", "")}'.strip(" ·")
    title_flag = " &middot; TITLE" if ev.get("is_title") else ""
    slate_rows.append(
        f"""
        <div class="{row_cls}">
            <div class="date-tile">
                <div class="date-mo">{ev["month"]}</div>
                <div class="date-num">{ev["day"]}</div>
            </div>
            <div class="slate-center">
                <div class="slate-matchup">{la}<span class="slate-sep">&bull;</span>{lb}</div>
                <div class="slate-sub"><strong>{ev["event"]}</strong>{title_flag} &middot; {loc_str}</div>
            </div>
            <div class="slate-time-col">
                <div class="slate-time">{t_str}</div>
                <div class="slate-wk">MAIN</div>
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
                <div class="result-wt">{res.get("wt", "")}</div>
                <div class="result-names">
                    <span class="res-win">{res["winner"]}</span>
                    <span class="res-def">DEF.</span>
                    <span class="res-lose">{res["loser"]}</span>
                </div>
                <div class="result-finish">
                    <div>{res.get("method", "FIN")}</div>
                    <div class="result-detail">{res.get("detail", "")}</div>
                </div>
            </div>
            """
        )
    last_event_html = f"""
    <details class="last-drawer">
        <summary class="last-summary">
            <span><span class="last-tag">LAST EVENT</span>{last_event["event"]} &middot; {last_event["month"]} {last_event["day"]}</span>
            <span>RESULTS &#9662;</span>
        </summary>
        <div class="last-body">
            {"".join(res_rows)}
        </div>
    </details>
    """

# Full Page Assembly
full_html = f"""
<div class="board-stage">
    <div class="{chassis_cls}">
        <span class="screw tl"></span>
        <span class="screw tr"></span>
        <span class="screw bl"></span>
        <span class="screw br"></span>

        <div class="bezel-bar">
            <div class="{bezel_cd_cls}">{countdown_text}</div>
            <div class="pilot-group">
                <span class="{pilot_cls}"></span>
                <span>{pilot_label}</span>
            </div>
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
                            <div class="brand-ufc">{brand_top}</div>
                            <div class="{brand_sub_cls}">{brand_sub}</div>
                        </div>
                        <div class="center-venue">
                            {hero.get("venue", "")}
                            <strong>{hero.get("city", "")}</strong>
                        </div>
                        <div class="center-div">
                            <div class="div-wt">{hero.get("weight_class", "")}</div>
                            {hero_title_line}
                        </div>
                    </div>

                    {render_fighter_col(hero["fighter_b"], flip_silhouette=True)}

                    <div class="schedule-col">
                        <div class="{big_readout_cls}">{big_readout_text}</div>
                        <div class="time-list">
                            <label for="drawer-main" class="time-row tier-1 open-main">
                                <span class="time-label">MAIN</span>
                                <span class="time-val">{main_row_time}</span>
                                <span class="tri"></span>
                            </label>
                            <label for="drawer-none" class="time-row tier-1 is-active close-main">
                                <span class="time-label">MAIN</span>
                                <span class="time-val">{main_row_time}</span>
                                <span class="tri"></span>
                            </label>

                            <label for="drawer-prelims" class="time-row tier-2 open-prelims">
                                <span class="time-label">PRELIMS</span>
                                <span class="time-val">{prelim_t}</span>
                                <span class="tri"></span>
                            </label>
                            <label for="drawer-none" class="time-row tier-2 is-active close-prelims">
                                <span class="time-label">PRELIMS</span>
                                <span class="time-val">{prelim_t}</span>
                                <span class="tri"></span>
                            </label>

                            <label for="drawer-early" class="time-row tier-3 open-early">
                                <span class="time-label">EARLY</span>
                                <span class="time-val">{early_t}</span>
                                <span class="tri"></span>
                            </label>
                            <label for="drawer-none" class="time-row tier-3 is-active close-early">
                                <span class="time-label">EARLY</span>
                                <span class="time-val">{early_t}</span>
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
            <div class="ticker-track">{ticker_html}</div>
        </div>
    </div>

    <div class="chassis">
        <span class="screw tl"></span>
        <span class="screw tr"></span>
        <span class="screw bl"></span>
        <span class="screw br"></span>

        <div class="bezel-bar">
            <div>UPCOMING SLATE</div>
            <div>MAIN</div>
        </div>

        <div class="glass-cavity">
            {"".join(slate_rows)}
        </div>
    </div>

    {last_event_html}
</div>
"""

st.markdown(clean_html(full_html), unsafe_allow_html=True)
