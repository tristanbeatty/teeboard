import base64
from datetime import date, datetime, timedelta
import json
from pathlib import Path
from zoneinfo import ZoneInfo
import streamlit as st


# ---------------------------------------------------------
# 1. HELPERS & PORTRAIT GENERATOR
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
    """Generate a subtle studio-lit fighter silhouette until live headshot URLs are connected."""
    transform = ' transform="translate(220,0) scale(-1,1)"' if flip else ""
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 220 220">'
        "<defs>"
        '<radialGradient id="rim" cx="42%" cy="24%" r="65%">'
        '<stop offset="0%" stop-color="#8FA3B0" stop-opacity="0.95"/>'
        '<stop offset="55%" stop-color="#35404B" stop-opacity="0.72"/>'
        '<stop offset="100%" stop-color="#11161C" stop-opacity="0.08"/>'
        "</radialGradient>"
        "</defs>"
        f'<g{transform} fill="url(#rim)">'
        '<ellipse cx="110" cy="68" rx="34" ry="43"/>'
        '<path d="M88 104 Q110 118 132 104 L136 128 L84 128 Z"/>'
        '<path d="M26 220 C32 152 62 126 110 126 C158 126 188 152 194 220 Z"/>'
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
            "date": f"{d.strftime('%a').upper()}, {d.strftime('%b').upper()} {d.strftime('%d')}",
        }

    upcoming = [
        {
            "id": "ufc-324",
            "event": "UFC 324",
            "short_name": "UFC 324",
            "is_ppv": True,
            "is_title": True,
            "weight_class": "LIGHTWEIGHT",
            "status": "UPCOMING",
            **fmt_parts(d1),
            "main_card_time": "9:00 PM",
            "prelim_time": "7:00 PM",
            "early_prelim_time": "5:00 PM",
            "timezone": "CST",
            "location": "T-MOBILE ARENA · LAS VEGAS",
            "fighter_a": {"name": "FIGHTER A", "rank": "C", "record": "26-1", "img": ""},
            "fighter_b": {"name": "FIGHTER B", "rank": "#1", "record": "22-3", "img": ""},
            "card": {
                "MAIN CARD": [
                    {"a": "FIGHTER A", "a_meta": "C · 26-1", "b": "FIGHTER B", "b_meta": "#1 · 22-3", "wt": "155 LB", "title": True, "rds": "5 RDS"},
                    {"a": "FIGHTER C", "a_meta": "#2 · 18-2", "b": "FIGHTER D", "b_meta": "#4 · 19-4", "wt": "170 LB", "title": False, "rds": "3 RDS"},
                    {"a": "FIGHTER E", "a_meta": "#5 · 15-1", "b": "FIGHTER F", "b_meta": "#7 · 21-6", "wt": "145 LB", "title": False, "rds": "3 RDS"},
                    {"a": "FIGHTER G", "a_meta": "#8 · 14-3", "b": "FIGHTER H", "b_meta": "#10 · 16-5", "wt": "185 LB", "title": False, "rds": "3 RDS"},
                    {"a": "FIGHTER I", "a_meta": "#11 · 12-1", "b": "FIGHTER J", "b_meta": "NR · 13-2", "wt": "135 LB", "title": False, "rds": "3 RDS"},
                ],
                "PRELIMS": [
                    {"a": "PRELIM A", "a_meta": "#14 · 16-4", "b": "PRELIM B", "b_meta": "NR · 11-2", "wt": "155 LB", "title": False, "rds": "3 RDS"},
                    {"a": "PRELIM C", "a_meta": "NR · 10-1", "b": "PRELIM D", "b_meta": "NR · 12-3", "wt": "125 LB", "title": False, "rds": "3 RDS"},
                    {"a": "PRELIM E", "a_meta": "NR · 9-0", "b": "PRELIM F", "b_meta": "NR · 14-4", "wt": "205 LB", "title": False, "rds": "3 RDS"},
                    {"a": "PRELIM G", "a_meta": "NR · 13-3", "b": "PRELIM H", "b_meta": "NR · 11-4", "wt": "145 LB", "title": False, "rds": "3 RDS"},
                ],
                "EARLY PRELIMS": [
                    {"a": "EARLY A", "a_meta": "NR · 8-1", "b": "EARLY B", "b_meta": "NR · 7-1", "wt": "170 LB", "title": False, "rds": "3 RDS"},
                    {"a": "EARLY C", "a_meta": "NR · 6-0", "b": "EARLY D", "b_meta": "NR · 9-2", "wt": "135 LB", "title": False, "rds": "3 RDS"},
                    {"a": "EARLY E", "a_meta": "NR · 11-3", "b": "EARLY F", "b_meta": "NR · 8-2", "wt": "265 LB", "title": False, "rds": "3 RDS"},
                ],
            },
        },
        {
            "id": "ufc-fn-vegas",
            "event": "UFC FIGHT NIGHT",
            "short_name": "UFC FN",
            "is_ppv": False,
            "is_title": False,
            "weight_class": "WELTERWEIGHT",
            "status": "SCHEDULED",
            **fmt_parts(d2),
            "main_card_time": "6:00 PM",
            "prelim_time": "3:00 PM",
            "early_prelim_time": "1:30 PM",
            "timezone": "CST",
            "location": "APEX · LAS VEGAS",
            "fighter_a": {"name": "FIGHTER K", "rank": "#6", "record": "17-2", "img": ""},
            "fighter_b": {"name": "FIGHTER L", "rank": "#9", "record": "20-5", "img": ""},
        },
        {
            "id": "ufc-325",
            "event": "UFC 325",
            "short_name": "UFC 325",
            "is_ppv": True,
            "is_title": True,
            "weight_class": "MIDDLEWEIGHT",
            "status": "SCHEDULED",
            **fmt_parts(d3),
            "main_card_time": "9:00 PM",
            "prelim_time": "7:00 PM",
            "early_prelim_time": "5:30 PM",
            "timezone": "CST",
            "location": "QUDOS BANK ARENA · SYDNEY",
            "fighter_a": {"name": "FIGHTER S", "rank": "C", "record": "22-2", "img": ""},
            "fighter_b": {"name": "FIGHTER T", "rank": "#2", "record": "19-1", "img": ""},
        },
        {
            "id": "ufc-fn-seattle",
            "event": "UFC FIGHT NIGHT",
            "short_name": "UFC FN",
            "is_ppv": False,
            "is_title": False,
            "weight_class": "BANTAMWEIGHT",
            "status": "SCHEDULED",
            **fmt_parts(d4),
            "main_card_time": "8:00 PM",
            "prelim_time": "5:00 PM",
            "early_prelim_time": "3:30 PM",
            "timezone": "CST",
            "location": "CLIMATE PLEDGE · SEATTLE",
            "fighter_a": {"name": "FIGHTER Y", "rank": "#4", "record": "18-3", "img": ""},
            "fighter_b": {"name": "FIGHTER Z", "rank": "#7", "record": "15-2", "img": ""},
        },
        {
            "id": "ufc-326",
            "event": "UFC 326",
            "short_name": "UFC 326",
            "is_ppv": True,
            "is_title": True,
            "weight_class": "FEATHERWEIGHT",
            "status": "SCHEDULED",
            **fmt_parts(d5),
            "main_card_time": "9:00 PM",
            "prelim_time": "7:00 PM",
            "early_prelim_time": "5:00 PM",
            "timezone": "CST",
            "location": "T-MOBILE ARENA · LAS VEGAS",
            "fighter_a": {"name": "CHAMPION X", "rank": "C", "record": "16-0", "img": ""},
            "fighter_b": {"name": "CONTENDER Y", "rank": "#1", "record": "24-4", "img": ""},
        },
    ]

    last_event = {
        "id": "ufc-last",
        "event": "UFC FIGHT NIGHT: TAMPA",
        "short_name": "UFC TAMPA",
        **fmt_parts(d_last),
        "location": "AMALIE ARENA · TAMPA",
        "results": [
            {"winner": "FIGHTER ALPHA", "loser": "FIGHTER BETA", "method": "TKO", "detail": "R3 2:18", "wt": "170 LB", "main": True},
            {"winner": "FIGHTER GAMMA", "loser": "FIGHTER DELTA", "method": "SUB", "detail": "R2 4:05", "wt": "155 LB", "main": False},
            {"winner": "FIGHTER EPSILON", "loser": "FIGHTER ZETA", "method": "UD", "detail": "R3 5:00", "wt": "145 LB", "main": False},
            {"winner": "FIGHTER ETA", "loser": "FIGHTER THETA", "method": "KO", "detail": "R1 1:34", "wt": "185 LB", "main": False},
            {"winner": "FIGHTER IOTA", "loser": "FIGHTER KAPPA", "method": "SD", "detail": "R3 5:00", "wt": "135 LB", "main": False},
        ],
    }

    return upcoming[:5], last_event, [], "DEMO", False


# ---------------------------------------------------------
# 3. LOAD DATA & COMPUTE DATES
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
# 4. PHYSICAL HARDWARE CSS (CLEAN SMOKED GLASS, NO DOTS)
# ---------------------------------------------------------
st.markdown(
    clean_html(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700;800&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

        .stApp {
            background-color: #090A0C;
        }

        .block-container {
            padding-top: 1.25rem !important;
            padding-bottom: 1.5rem !important;
            max-width: 1000px !important;
        }

        .board-stage {
            width: 100%;
            margin: 0 auto;
            font-family: 'JetBrains Mono', monospace;
            -webkit-font-smoothing: antialiased;
        }

        /* Separated Matte Anodized Metal Chassis Units */
        .chassis {
            position: relative;
            background: linear-gradient(168deg, #22262D 0%, #15181D 48%, #0D0F12 100%);
            border: 1px solid #2D323C;
            border-radius: 14px;
            padding: 16px 18px 18px 18px;
            box-shadow:
                inset 0 1px 0 rgba(255, 255, 255, 0.13),
                inset 0 -1px 0 rgba(0, 0, 0, 0.9),
                0 24px 52px rgba(0, 0, 0, 0.8),
                0 6px 16px rgba(0, 0, 0, 0.58);
            margin-bottom: 22px;
        }

        .chassis.ppv-chassis {
            border-color: rgba(0, 176, 191, 0.44);
            box-shadow:
                inset 0 1px 0 rgba(0, 210, 228, 0.18),
                inset 0 -1px 0 rgba(0, 0, 0, 0.9),
                0 0 30px rgba(0, 176, 191, 0.14),
                0 24px 52px rgba(0, 0, 0, 0.82);
        }

        /* Corner hex fasteners */
        .screw {
            position: absolute;
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background: radial-gradient(circle at 35% 35%, #3F4552 0%, #16191E 65%, #090A0C 100%);
            box-shadow:
                inset 0 1px 1px rgba(0, 0, 0, 0.95),
                0 1px 0 rgba(255, 255, 255, 0.08);
            z-index: 8;
        }
        .screw.tl { top: 10px; left: 10px; }
        .screw.tr { top: 10px; right: 10px; }
        .screw.bl { bottom: 10px; left: 10px; }
        .screw.br { bottom: 10px; right: 10px; }

        /* Top Bezel Strip */
        .bezel-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0 14px 11px 14px;
            font-size: 0.65rem;
            letter-spacing: 0.18em;
            color: #6B7280;
            text-transform: uppercase;
            text-shadow: 0 -1px 0 rgba(0, 0, 0, 0.95), 0 1px 0 rgba(255, 255, 255, 0.05);
            user-select: none;
        }

        .pilot-group {
            display: inline-flex;
            align-items: center;
            gap: 8px;
        }

        .pilot-led {
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background: radial-gradient(circle at 35% 35%, #7BEAF4 0%, #00B0BF 55%, #004E56 100%);
            box-shadow: 0 0 0 2px #0B0C0E, 0 0 8px rgba(0, 176, 191, 0.72);
        }

        .pilot-led.live {
            background: radial-gradient(circle at 35% 35%, #FF9E99 0%, #FF3B30 55%, #7F1D1D 100%);
            box-shadow: 0 0 0 2px #0B0C0E, 0 0 10px rgba(255, 59, 48, 0.9);
            animation: pulse-live 1.4s ease-in-out infinite;
        }

        @keyframes pulse-live {
            0%, 100% { opacity: 1; transform: scale(1); }
            50% { opacity: 0.45; transform: scale(0.92); }
        }

        /* Clean Recessed Smoked Glass Cavity (No Fake Dots) */
        .glass-cavity {
            position: relative;
            background: linear-gradient(180deg, #07090C 0%, #040507 100%);
            border-radius: 8px;
            border: 1px solid #090A0C;
            box-shadow:
                inset 0 6px 20px rgba(0, 0, 0, 0.98),
                inset 0 0 0 1px rgba(255, 255, 255, 0.045),
                0 1px 0 rgba(255, 255, 255, 0.08);
            overflow: hidden;
        }

        /* Subtle smooth smoked-glass surface sheen */
        .glass-cavity::after {
            content: "";
            position: absolute;
            inset: 0;
            background: linear-gradient(
                122deg,
                rgba(255, 255, 255, 0.04) 0%,
                rgba(255, 255, 255, 0.01) 30%,
                transparent 32%
            );
            z-index: 6;
            pointer-events: none;
        }

        /* Reset native details/summary markers for Safari & Chrome */
        details.doll-root > summary,
        details.nest-drawer > summary,
        details.last-drawer > summary {
            list-style: none;
            cursor: pointer;
            user-select: none;
        }

        details.doll-root > summary::-webkit-details-marker,
        details.nest-drawer > summary::-webkit-details-marker,
        details.last-drawer > summary::-webkit-details-marker {
            display: none;
        }

        /* Clickable Hero Summary */
        .hero-summary {
            position: relative;
            overflow: hidden;
            display: block;
            background: radial-gradient(circle at 26% 50%, rgba(0, 176, 191, 0.06), transparent 60%);
            transition: background-color 0.16s ease;
        }

        .hero-summary.ppv-hero {
            background:
                radial-gradient(circle at 22% 45%, rgba(0, 176, 191, 0.13), transparent 56%),
                linear-gradient(180deg, rgba(0, 176, 191, 0.045) 0%, transparent 100%);
            box-shadow: inset 0 2px 0 rgba(0, 176, 191, 0.48);
        }

        .hero-summary:hover {
            background-color: rgba(0, 176, 191, 0.03);
        }

        /* Background Fighter Silhouettes / Headshots (Anchored Inside Hero Only) */
        .portrait-wrap {
            position: absolute;
            inset: 0;
            pointer-events: none;
            z-index: 1;
            overflow: hidden;
        }

        .portrait-img {
            position: absolute;
            bottom: -8px;
            height: 170px;
            width: auto;
            opacity: 0.34;
            filter: contrast(1.12) saturate(0.45);
            -webkit-mask-image: linear-gradient(to bottom, rgba(0, 0, 0, 0.95) 32%, rgba(0, 0, 0, 0) 100%);
            mask-image: linear-gradient(to bottom, rgba(0, 0, 0, 0.95) 32%, rgba(0, 0, 0, 0) 100%);
        }

        .portrait-img.left { left: 10px; }
        .portrait-img.right { left: 265px; }

        .portrait-scrim {
            position: absolute;
            inset: 0;
            background: linear-gradient(
                90deg,
                rgba(5, 6, 8, 0.34) 0%,
                rgba(5, 6, 8, 0.62) 55%,
                rgba(5, 6, 8, 0.94) 74%
            );
            z-index: 2;
            pointer-events: none;
        }

        .hero-grid {
            position: relative;
            z-index: 3;
            display: grid;
            grid-template-columns: minmax(0, 1.72fr) minmax(225px, 1fr);
            align-items: center;
            padding: 24px 26px 20px 26px;
            gap: 22px;
        }

        .hero-left {
            min-width: 0;
        }

        .hero-badges {
            display: flex;
            align-items: center;
            flex-wrap: wrap;
            gap: 8px;
            margin-bottom: 8px;
        }

        .event-tag {
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.16em;
            color: #00B0BF;
            text-shadow: 0 0 10px rgba(0, 176, 191, 0.4);
            text-transform: uppercase;
        }

        .badge-ppv {
            font-size: 0.62rem;
            font-weight: 700;
            letter-spacing: 0.14em;
            padding: 2px 7px;
            border-radius: 3px;
            background: rgba(0, 176, 191, 0.16);
            border: 1px solid rgba(0, 176, 191, 0.62);
            color: #5CE8F5;
            box-shadow: 0 0 10px rgba(0, 176, 191, 0.24);
        }

        .badge-title {
            font-size: 0.62rem;
            font-weight: 700;
            letter-spacing: 0.14em;
            padding: 2px 7px;
            border-radius: 3px;
            background: rgba(244, 241, 234, 0.09);
            border: 1px solid rgba(244, 241, 234, 0.36);
            color: #F4F1EA;
        }

        .badge-countdown {
            font-size: 0.7rem;
            font-weight: 700;
            letter-spacing: 0.13em;
            color: #00D2E4;
        }

        .badge-countdown.live {
            color: #FF4D43;
            text-shadow: 0 0 10px rgba(255, 59, 48, 0.75);
        }

        .hero-fighters {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: clamp(1.5rem, 3.2vw, 2.7rem);
            font-weight: 800;
            line-height: 1.03;
            letter-spacing: 0.025em;
            color: #F4F1EA;
            text-shadow: 0 2px 12px rgba(0, 0, 0, 0.85), 0 0 14px rgba(244, 241, 234, 0.14);
            text-transform: uppercase;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
            margin: 0 0 6px 0;
        }

        .hero-vs {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.38em;
            font-weight: 600;
            color: #6B7280;
            vertical-align: middle;
            margin: 0 10px;
            letter-spacing: 0.1em;
            text-shadow: none;
        }

        .hero-records {
            display: flex;
            align-items: center;
            gap: 10px;
            font-size: 0.72rem;
            letter-spacing: 0.09em;
            color: #B4BECB;
            margin-bottom: 7px;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .rank-pill {
            color: #00D2E4;
            font-weight: 700;
            margin-right: 4px;
        }

        .rec-sep {
            color: #4B5563;
        }

        .hero-location {
            font-size: 0.7rem;
            letter-spacing: 0.12em;
            color: #717A87;
            text-transform: uppercase;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        /* Right Side Date / Time Readout */
        .hero-time-col {
            border-left: 1px solid #181C24;
            padding-left: 22px;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: flex-end;
            text-align: right;
            font-variant-numeric: tabular-nums;
            min-width: 0;
        }

        .hero-primary {
            font-size: clamp(1.6rem, 2.5vw, 2.25rem);
            font-weight: 700;
            line-height: 1.04;
            letter-spacing: -0.01em;
            color: #00B0BF;
            text-shadow:
                0 0 16px rgba(0, 176, 191, 0.42),
                0 0 3px rgba(0, 176, 191, 0.55);
            white-space: nowrap;
            text-transform: uppercase;
        }

        .hero-primary.live-primary {
            color: #FF4D43;
            text-shadow:
                0 0 14px rgba(255, 59, 48, 0.6),
                0 0 3px rgba(255, 77, 67, 0.8);
        }

        .hero-tz {
            font-size: 0.74rem;
            font-weight: 600;
            color: #007C87;
            margin-left: 4px;
            letter-spacing: 0.08em;
            text-shadow: none;
        }

        .hero-secondary {
            margin-top: 8px;
            font-size: 0.88rem;
            font-weight: 600;
            letter-spacing: 0.1em;
            color: #E2E8F0;
            white-space: nowrap;
            text-transform: uppercase;
        }

        .hero-prelims {
            margin-top: 4px;
            font-size: 0.66rem;
            letter-spacing: 0.1em;
            color: #647080;
            white-space: nowrap;
            text-transform: uppercase;
        }

        .hero-expand-cue {
            margin-top: 12px;
            display: inline-flex;
            align-items: center;
            gap: 6px;
            font-size: 0.62rem;
            font-weight: 700;
            letter-spacing: 0.15em;
            color: #00B0BF;
            text-transform: uppercase;
            padding: 3px 8px;
            border-radius: 4px;
            background: rgba(0, 176, 191, 0.08);
            border: 1px solid rgba(0, 176, 191, 0.28);
        }

        .chev {
            display: inline-block;
            width: 6px;
            height: 6px;
            border-right: 1.5px solid currentColor;
            border-bottom: 1.5px solid currentColor;
            transform: rotate(45deg);
            margin-top: -2px;
            transition: transform 0.18s ease;
        }

        details.doll-root[open] > summary .hero-expand-cue .chev,
        details.nest-drawer[open] > summary .chev,
        details.last-drawer[open] > summary .chev {
            transform: rotate(-135deg);
            margin-top: 3px;
        }

        /* -----------------------------------------------------
           RUSSIAN NESTING DOLL LAYERS (INSIDE HERO ONLY)
           ----------------------------------------------------- */
        .nest-layer-1 {
            position: relative;
            z-index: 3;
            background: #05070A;
            border-top: 1px solid rgba(0, 176, 191, 0.28);
            padding: 14px 20px 18px 20px;
            box-shadow: inset 0 8px 18px rgba(0, 0, 0, 0.75);
        }

        .nest-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0 6px 10px 6px;
            border-bottom: 1px solid #131820;
            margin-bottom: 6px;
            font-size: 0.66rem;
            font-weight: 700;
            letter-spacing: 0.18em;
            color: #00B0BF;
            text-transform: uppercase;
        }

        .nest-header span.muted {
            color: #647080;
            font-weight: 500;
        }

        .bout-row {
            display: grid;
            grid-template-columns: 72px minmax(0, 1fr) 82px;
            align-items: center;
            gap: 14px;
            padding: 10px 10px;
            border-bottom: 1px solid #10141C;
            border-radius: 4px;
        }

        .bout-row:last-of-type {
            border-bottom: none;
        }

        .bout-row.title-bout {
            background: linear-gradient(90deg, rgba(0, 176, 191, 0.09) 0%, transparent 60%);
            box-shadow: inset 2px 0 0 #00B0BF;
        }

        .bout-wt {
            font-size: 0.7rem;
            font-weight: 700;
            color: #00B0BF;
            letter-spacing: 0.08em;
        }

        .bout-center {
            min-width: 0;
        }

        .bout-fighters {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: clamp(1.05rem, 1.9vw, 1.38rem);
            font-weight: 700;
            letter-spacing: 0.03em;
            color: #F4F1EA;
            text-transform: uppercase;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .bout-meta {
            font-size: 0.65rem;
            letter-spacing: 0.08em;
            color: #6E7785;
            margin-top: 2px;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .bout-rds {
            text-align: right;
            font-size: 0.68rem;
            font-weight: 700;
            letter-spacing: 0.1em;
            color: #8B95A5;
            white-space: nowrap;
        }

        .bout-rds.title-rds {
            color: #F4F1EA;
        }

        /* Nested Layer 2 (Prelims) & Layer 3 (Early Prelims) */
        details.nest-drawer {
            margin-top: 12px;
            background: #080B0F;
            border: 1px solid #181E27;
            border-left: 3px solid #007C87;
            border-radius: 6px;
            overflow: hidden;
            box-shadow: inset 0 2px 10px rgba(0, 0, 0, 0.75);
        }

        details.nest-drawer.depth-3 {
            margin-top: 10px;
            background: #0A0E14;
            border-color: #1D2430;
            border-left-color: #3D5661;
        }

        .nest-summary {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 11px 14px;
            font-size: 0.68rem;
            font-weight: 700;
            letter-spacing: 0.16em;
            color: #CBD5E1;
            text-transform: uppercase;
            transition: background-color 0.14s ease;
        }

        .nest-summary:hover {
            background-color: rgba(0, 176, 191, 0.06);
            color: #F4F1EA;
        }

        .nest-summary-left {
            display: inline-flex;
            align-items: center;
            gap: 10px;
        }

        .nest-count {
            font-size: 0.62rem;
            color: #00B0BF;
            font-weight: 600;
            letter-spacing: 0.12em;
        }

        .nest-summary-right {
            display: inline-flex;
            align-items: center;
            gap: 10px;
            color: #6B7280;
            font-size: 0.66rem;
        }

        .nest-body {
            padding: 6px 14px 14px 14px;
            border-top: 1px solid #141922;
        }

        /* Recessed Ticker Strip inside Bottom of Hero Chassis */
        .ticker-rail {
            margin-top: 14px;
            position: relative;
            background: #040506;
            border-radius: 5px;
            border: 1px solid #090A0C;
            box-shadow:
                inset 0 3px 10px rgba(0, 0, 0, 0.95),
                0 1px 0 rgba(255, 255, 255, 0.07);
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
            color: #9CA3AF;
        }

        .ticker-chunk strong {
            color: #00B0BF;
            font-weight: 700;
            text-shadow: 0 0 8px rgba(0, 176, 191, 0.3);
        }

        .ticker-div {
            color: #374151;
            margin: 0 11px;
        }

        @keyframes slow-crawl {
            0% { transform: translateX(0%); }
            100% { transform: translateX(-50%); }
        }

        /* Separate Lower Chassis: Clean Scannable Future Slate */
        .slate-row {
            position: relative;
            z-index: 3;
            display: grid;
            grid-template-columns: 74px minmax(0, 1fr) auto;
            align-items: center;
            gap: 18px;
            padding: 15px 24px;
            border-bottom: 1px solid #12151C;
            font-variant-numeric: tabular-nums;
            transition: background-color 0.15s ease;
        }

        .slate-row:last-child {
            border-bottom: none;
        }

        .slate-row:hover {
            background-color: rgba(0, 176, 191, 0.035);
        }

        .slate-row.ppv-row {
            background: linear-gradient(90deg, rgba(0, 176, 191, 0.075) 0%, transparent 48%);
            box-shadow: inset 3px 0 0 #00B0BF;
        }

        .date-tile {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            background: #0B0D11;
            border: 1px solid #1A1E26;
            border-radius: 5px;
            padding: 6px 5px;
            box-shadow: inset 0 2px 6px rgba(0, 0, 0, 0.88);
            line-height: 1.08;
        }

        .slate-row.ppv-row .date-tile {
            border-color: rgba(0, 176, 191, 0.45);
        }

        .date-mo {
            font-size: 0.62rem;
            letter-spacing: 0.16em;
            color: #00B0BF;
            font-weight: 700;
        }

        .date-num {
            font-size: 1.18rem;
            font-weight: 700;
            color: #F4F1EA;
            margin-top: 2px;
        }

        .slate-center {
            min-width: 0;
        }

        .slate-matchup {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: clamp(1.1rem, 2vw, 1.5rem);
            font-weight: 700;
            letter-spacing: 0.03em;
            color: #F4F1EA;
            line-height: 1.1;
            text-transform: uppercase;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .slate-vs {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.46em;
            color: #525866;
            margin: 0 7px;
            vertical-align: middle;
        }

        .slate-sub {
            font-size: 0.69rem;
            letter-spacing: 0.1em;
            color: #6B7280;
            margin-top: 3px;
            text-transform: uppercase;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .slate-sub strong {
            color: #9CA3AF;
            font-weight: 600;
        }

        .slate-ppv-tag {
            color: #00D2E4;
            font-weight: 700;
            margin-right: 6px;
        }

        .slate-time-col {
            text-align: right;
            white-space: nowrap;
        }

        .slate-time {
            font-size: 0.94rem;
            font-weight: 600;
            color: #CBD5E1;
        }

        .slate-row.ppv-row .slate-time {
            color: #00D2E4;
            text-shadow: 0 0 10px rgba(0, 176, 191, 0.32);
        }

        .slate-wk {
            font-size: 0.62rem;
            letter-spacing: 0.13em;
            color: #525866;
            margin-top: 2px;
        }

        /* Slim Spoiler-Free Last Event Drawer (48h Window) */
        details.last-drawer {
            background: linear-gradient(168deg, #1A1D23 0%, #111318 100%);
            border: 1px solid #262A33;
            border-radius: 10px;
            overflow: hidden;
            box-shadow: 0 12px 28px rgba(0, 0, 0, 0.65);
        }

        .last-summary {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 12px 20px;
            font-size: 0.68rem;
            font-weight: 700;
            letter-spacing: 0.16em;
            color: #9CA3AF;
            text-transform: uppercase;
        }

        .last-summary:hover {
            color: #F4F1EA;
        }

        .last-tag {
            color: #00B0BF;
            margin-right: 10px;
        }

        .last-body {
            background: #050608;
            border-top: 1px solid #181C24;
            padding: 8px 18px 14px 18px;
        }

        .result-winner {
            color: #00D2E4;
        }

        .result-loser {
            color: #717A87;
        }

        .result-finish {
            text-align: right;
            font-size: 0.74rem;
            font-weight: 700;
            color: #00B0BF;
            white-space: nowrap;
        }

        .result-detail {
            font-size: 0.6rem;
            font-weight: 500;
            color: #6B7280;
            margin-top: 2px;
        }

        @media (max-width: 720px) {
            .hero-grid {
                grid-template-columns: 1fr;
                padding: 20px 18px;
                gap: 16px;
            }
            .hero-time-col {
                border-left: none;
                border-top: 1px solid #181C24;
                padding-left: 0;
                padding-top: 14px;
                align-items: flex-start;
                text-align: left;
            }
            .portrait-img.right { left: 165px; }
            .slate-row {
                grid-template-columns: 64px minmax(0, 1fr);
                padding: 14px 16px;
                gap: 12px;
            }
            .slate-time-col {
                grid-column: 2;
                text-align: left;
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
def render_bout_list(bouts: list) -> str:
    if not bouts:
        return '<div class="bout-meta" style="padding:10px 6px;">BOUTS TO BE ANNOUNCED</div>'
    rows = []
    for b in bouts:
        row_cls = "bout-row title-bout" if b.get("title") else "bout-row"
        rds_cls = "bout-rds title-rds" if b.get("title") else "bout-rds"
        rds_text = "TITLE · 5R" if b.get("title") else b.get("rds", "3 RDS")
        rows.append(
            f"""
            <div class="{row_cls}">
                <div class="bout-wt">{b.get("wt", "")}</div>
                <div class="bout-center">
                    <div class="bout-fighters">{b["a"]}<span class="slate-vs">VS</span>{b["b"]}</div>
                    <div class="bout-meta">{b.get("a_meta", "")} &nbsp;//&nbsp; {b.get("b_meta", "")}</div>
                </div>
                <div class="{rds_cls}">{rds_text}</div>
            </div>
            """
        )
    return "".join(rows)


def build_ticker_html(events_list: list, custom_items: list) -> str:
    chunks = []
    if custom_items:
        for item in custom_items:
            chunks.append(
                f'<span class="ticker-chunk"><strong>{item.get("tag", "UFC")}</strong>'
                f'<span class="ticker-div">/</span>{item.get("text", "")}</span>'
            )
    else:
        for ev in events_list:
            fa = ev["fighter_a"]["name"]
            fb = ev["fighter_b"]["name"]
            tz = ev.get("timezone", "")
            tz_s = f" {tz}" if tz else ""
            chunks.append(
                f'<span class="ticker-chunk">'
                f'<strong>{ev["short_name"]}</strong>'
                f'<span class="ticker-div">/</span>'
                f'{fa} VS {fb}'
                f'<span class="ticker-div">&bull;</span>'
                f'{ev["date"]} &middot; {ev["main_card_time"]}{tz_s}'
                f'</span>'
            )
    return "".join(chunks) * 2


# Hero metadata
fa = hero["fighter_a"]
fb = hero["fighter_b"]
img_a = fa.get("img") or SILHOUETTE_LEFT
img_b = fb.get("img") or SILHOUETTE_RIGHT

chassis_cls = "chassis ppv-chassis" if hero.get("is_ppv") else "chassis"
hero_cls = "hero-summary ppv-hero" if hero.get("is_ppv") else "hero-summary"
pilot_cls = "pilot-led live" if is_live_now else "pilot-led"
pilot_label = "LIVE NOW" if is_live_now else ("LIVE FEED" if is_live_feed else "DEMO FEED")

badges_html = f'<span class="event-tag">{hero["event"]}</span>'
if hero.get("is_ppv"):
    badges_html += '<span class="badge-ppv">PPV</span>'
if hero.get("is_title"):
    badges_html += '<span class="badge-title">TITLE BOUT</span>'
cd_cls = "badge-countdown live" if is_live_now else "badge-countdown"
badges_html += f'<span class="{cd_cls}">&bull; {countdown_text}</span>'

tz = hero.get("timezone", "")
tz_span = f'<span class="hero-tz">{tz}</span>' if tz else ""
if is_live_now:
    primary_cls = "hero-primary live-primary"
    primary_html = "LIVE NOW"
    secondary_html = f'MAIN {hero["main_card_time"]} {tz}'.strip()
elif is_fight_day:
    primary_cls = "hero-primary"
    primary_html = f'{hero["main_card_time"]}{tz_span}'
    secondary_html = f'TODAY &middot; {hero["month"]} {hero["day"]}'
else:
    primary_cls = "hero-primary"
    primary_html = f'{hero["weekday"]} {hero["month"]} {hero["day"]}'
    secondary_html = f'MAIN {hero["main_card_time"]} {tz}'.strip()

prelim_parts = []
if hero.get("prelim_time"):
    prelim_parts.append(f'PRELIMS {hero["prelim_time"]}')
if hero.get("early_prelim_time"):
    prelim_parts.append(f'EARLY {hero["early_prelim_time"]}')
prelim_line = " · ".join(prelim_parts)

# Nested Hero Card Layers (Main Card -> Prelims -> Early Prelims)
hero_card = hero.get("card", {})
main_bouts = hero_card.get("MAIN CARD", [])
prelim_bouts = hero_card.get("PRELIMS", [])
early_bouts = hero_card.get("EARLY PRELIMS", [])

early_drawer_html = ""
if early_bouts:
    early_drawer_html = f"""
    <details class="nest-drawer depth-3">
        <summary class="nest-summary">
            <span class="nest-summary-left">
                <span>EARLY PRELIMS</span>
                <span class="nest-count">{len(early_bouts)} BOUTS</span>
            </span>
            <span class="nest-summary-right">
                <span>{hero.get("early_prelim_time", "TBA")} {tz}</span>
                <span class="chev"></span>
            </span>
        </summary>
        <div class="nest-body">
            {render_bout_list(early_bouts)}
        </div>
    </details>
    """

prelim_drawer_html = ""
if prelim_bouts or early_bouts:
    prelim_drawer_html = f"""
    <details class="nest-drawer depth-2">
        <summary class="nest-summary">
            <span class="nest-summary-left">
                <span>PRELIMS</span>
                <span class="nest-count">{len(prelim_bouts)} BOUTS</span>
            </span>
            <span class="nest-summary-right">
                <span>{hero.get("prelim_time", "TBA")} {tz}</span>
                <span class="chev"></span>
            </span>
        </summary>
        <div class="nest-body">
            {render_bout_list(prelim_bouts)}
            {early_drawer_html}
        </div>
    </details>
    """

ticker_html = build_ticker_html(upcoming, custom_ticker)

# Separate Lower Chassis: Future Bouts Slate
slate_rows = []
for ev in future_slate:
    s_fa = ev["fighter_a"]
    s_fb = ev["fighter_b"]
    row_cls = "slate-row ppv-row" if ev.get("is_ppv") else "slate-row"
    ppv_tag = '<span class="slate-ppv-tag">PPV</span>' if ev.get("is_ppv") else ""
    title_suffix = " &middot; TITLE" if ev.get("is_title") else ""
    tz_row = ev.get("timezone", "")
    slate_rows.append(
        f"""
        <div class="{row_cls}">
            <div class="date-tile">
                <div class="date-mo">{ev["month"]}</div>
                <div class="date-num">{ev["day"]}</div>
            </div>
            <div class="slate-center">
                <div class="slate-matchup">{s_fa["name"]}<span class="slate-vs">VS</span>{s_fb["name"]}</div>
                <div class="slate-sub">{ppv_tag}<strong>{ev["event"]}</strong>{title_suffix} &middot; {ev.get("location", "TBA")}</div>
            </div>
            <div class="slate-time-col">
                <div class="slate-time">{ev["main_card_time"]}</div>
                <div class="slate-wk">{ev["weekday"]} {tz_row}</div>
            </div>
        </div>
        """
    )

# Optional Spoiler-Free Last Event Drawer (48h window)
last_event_html = ""
if show_last_event and last_event:
    res_rows = []
    for res in last_event.get("results", []):
        row_cls = "bout-row title-bout" if res.get("main") else "bout-row"
        res_rows.append(
            f"""
            <div class="{row_cls}">
                <div class="bout-wt">{res.get("wt", "")}</div>
                <div class="bout-center">
                    <div class="bout-fighters">
                        <span class="result-winner">{res["winner"]}</span>
                        <span class="slate-vs">DEF.</span>
                        <span class="result-loser">{res["loser"]}</span>
                    </div>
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
            <span class="nest-summary-right"><span>SPOILER-FREE &middot; TAP FOR RESULTS</span><span class="chev"></span></span>
        </summary>
        <div class="last-body">
            {"".join(res_rows)}
        </div>
    </details>
    """

# Assemble Full Page HTML
full_html = f"""
<div class="board-stage">
    <div class="{chassis_cls}">
        <span class="screw tl"></span>
        <span class="screw tr"></span>
        <span class="screw bl"></span>
        <span class="screw br"></span>

        <div class="bezel-bar">
            <div>SYNC {last_synced}</div>
            <div class="pilot-group">
                <span class="{pilot_cls}"></span>
                <span>{pilot_label}</span>
            </div>
        </div>

        <div class="glass-cavity">
            <details class="doll-root">
                <summary class="{hero_cls}">
                    <div class="portrait-wrap">
                        <img class="portrait-img left" src="{img_a}" alt="" />
                        <img class="portrait-img right" src="{img_b}" alt="" />
                    </div>
                    <div class="portrait-scrim"></div>

                    <div class="hero-grid">
                        <div class="hero-left">
                            <div class="hero-badges">{badges_html}</div>
                            <div class="hero-fighters">{fa["name"]}<span class="hero-vs">VS</span>{fb["name"]}</div>
                            <div class="hero-records">
                                <span><span class="rank-pill">{fa.get("rank", "NR")}</span>{fa.get("record", "")}</span>
                                <span class="rec-sep">//</span>
                                <span><span class="rank-pill">{fb.get("rank", "NR")}</span>{fb.get("record", "")}</span>
                                <span class="rec-sep">&bull;</span>
                                <span>{hero.get("weight_class", "")}</span>
                            </div>
                            <div class="hero-location">{hero.get("location", "TBA")}</div>
                        </div>
                        <div class="hero-time-col">
                            <div class="{primary_cls}">{primary_html}</div>
                            <div class="hero-secondary">{secondary_html}</div>
                            <div class="hero-prelims">{prelim_line}</div>
                            <div class="hero-expand-cue"><span>FULL CARD</span><span class="chev"></span></div>
                        </div>
                    </div>
                </summary>

                <div class="nest-layer-1">
                    <div class="nest-header">
                        <span>MAIN CARD</span>
                        <span class="muted">{len(main_bouts)} BOUTS &middot; {hero["main_card_time"]} {tz}</span>
                    </div>
                    {render_bout_list(main_bouts)}
                    {prelim_drawer_html}
                </div>
            </details>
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
            <div>MAIN CARD</div>
        </div>

        <div class="glass-cavity">
            {"".join(slate_rows)}
        </div>
    </div>

    {last_event_html}
</div>
"""

st.markdown(clean_html(full_html), unsafe_allow_html=True)
