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
    """Strip leading indentation so Markdown never renders HTML as a code block."""
    return "\n".join(line.strip() for line in html.splitlines() if line.strip())


def get_now_local() -> datetime:
    try:
        return datetime.now(ZoneInfo("America/Chicago"))
    except Exception:
        return datetime.now()


def make_silhouette_uri(flip: bool = False) -> str:
    """Generate a studio-lit fighter silhouette until live headshot URLs are connected."""
    transform = ' transform="translate(220,0) scale(-1,1)"' if flip else ""
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 220 220">'
        "<defs>"
        '<radialGradient id="rim" cx="42%" cy="24%" r="65%">'
        '<stop offset="0%" stop-color="#8FA3B0" stop-opacity="0.95"/>'
        '<stop offset="55%" stop-color="#35404B" stop-opacity="0.72"/>'
        '<stop offset="100%" stop-color="#11161C" stop-opacity="0.1"/>'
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
            "status": "UPCOMING",  # Change to "LIVE" to preview fight-night Live state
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
            "card": {
                "MAIN CARD": [
                    {"a": "FIGHTER K", "a_meta": "#6 · 17-2", "b": "FIGHTER L", "b_meta": "#9 · 20-5", "wt": "170 LB", "title": False, "rds": "5 RDS"},
                    {"a": "FIGHTER M", "a_meta": "#10 · 14-3", "b": "FIGHTER N", "b_meta": "#12 · 15-4", "wt": "155 LB", "title": False, "rds": "3 RDS"},
                    {"a": "FIGHTER O", "a_meta": "NR · 11-1", "b": "FIGHTER P", "b_meta": "NR · 13-2", "wt": "185 LB", "title": False, "rds": "3 RDS"},
                    {"a": "FIGHTER Q", "a_meta": "#13 · 16-4", "b": "FIGHTER R", "b_meta": "NR · 12-3", "wt": "135 LB", "title": False, "rds": "3 RDS"},
                ],
                "PRELIMS": [
                    {"a": "FN PRELIM A", "a_meta": "NR · 10-2", "b": "FN PRELIM B", "b_meta": "NR · 12-4", "wt": "145 LB", "title": False, "rds": "3 RDS"},
                    {"a": "FN PRELIM C", "a_meta": "NR · 9-1", "b": "FN PRELIM D", "b_meta": "NR · 8-2", "wt": "135 LB", "title": False, "rds": "3 RDS"},
                ],
                "EARLY PRELIMS": [
                    {"a": "FN EARLY A", "a_meta": "NR · 7-1", "b": "FN EARLY B", "b_meta": "NR · 6-2", "wt": "125 LB", "title": False, "rds": "3 RDS"},
                    {"a": "FN EARLY C", "a_meta": "NR · 8-0", "b": "FN EARLY D", "b_meta": "NR · 9-3", "wt": "155 LB", "title": False, "rds": "3 RDS"},
                ],
            },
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
            "card": {
                "MAIN CARD": [
                    {"a": "FIGHTER S", "a_meta": "C · 22-2", "b": "FIGHTER T", "b_meta": "#2 · 19-1", "wt": "185 LB", "title": True, "rds": "5 RDS"},
                    {"a": "FIGHTER U", "a_meta": "#3 · 16-2", "b": "FIGHTER V", "b_meta": "#5 · 18-3", "wt": "205 LB", "title": False, "rds": "3 RDS"},
                    {"a": "FIGHTER W", "a_meta": "#6 · 14-1", "b": "FIGHTER X", "b_meta": "#8 · 15-4", "wt": "155 LB", "title": False, "rds": "3 RDS"},
                ],
                "PRELIMS": [
                    {"a": "SYD PRELIM A", "a_meta": "NR · 11-2", "b": "SYD PRELIM B", "b_meta": "NR · 10-2", "wt": "170 LB", "title": False, "rds": "3 RDS"},
                ],
                "EARLY PRELIMS": [
                    {"a": "SYD EARLY A", "a_meta": "NR · 8-1", "b": "SYD EARLY B", "b_meta": "NR · 7-0", "wt": "145 LB", "title": False, "rds": "3 RDS"},
                ],
            },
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
            "card": {
                "MAIN CARD": [
                    {"a": "FIGHTER Y", "a_meta": "#4 · 18-3", "b": "FIGHTER Z", "b_meta": "#7 · 15-2", "wt": "135 LB", "title": False, "rds": "5 RDS"},
                    {"a": "SEA CO A", "a_meta": "#9 · 14-2", "b": "SEA CO B", "b_meta": "#11 · 17-5", "wt": "145 LB", "title": False, "rds": "3 RDS"},
                ],
                "PRELIMS": [
                    {"a": "SEA PRELIM A", "a_meta": "NR · 9-2", "b": "SEA PRELIM B", "b_meta": "NR · 10-3", "wt": "155 LB", "title": False, "rds": "3 RDS"},
                ],
                "EARLY PRELIMS": [],
            },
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
            "card": {
                "MAIN CARD": [
                    {"a": "CHAMPION X", "a_meta": "C · 16-0", "b": "CONTENDER Y", "b_meta": "#1 · 24-4", "wt": "145 LB", "title": True, "rds": "5 RDS"},
                    {"a": "PPV CO A", "a_meta": "#3 · 15-1", "b": "PPV CO B", "b_meta": "#5 · 19-3", "wt": "155 LB", "title": False, "rds": "3 RDS"},
                ],
                "PRELIMS": [],
                "EARLY PRELIMS": [],
            },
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
# 3. STATE MANAGEMENT
# ---------------------------------------------------------
now_local = get_now_local()
today = now_local.date()
upcoming, last_event, custom_ticker, last_synced, is_live_feed = load_board_data(today)

if "ufc_view" not in st.session_state:
    st.session_state.ufc_view = "home"
if "ufc_section" not in st.session_state:
    st.session_state.ufc_section = "MAIN CARD"

# Check if Last Event is within 48 hours (0 to 2 days ago)
show_last_event = False
if last_event:
    le_date = parse_iso_date(last_event.get("iso_date", ""))
    if le_date is not None and 0 <= (today - le_date).days <= 2:
        show_last_event = True

event_map = {ev["id"]: ev for ev in upcoming}
if st.session_state.ufc_view not in ("home", "last_event") and st.session_state.ufc_view not in event_map:
    st.session_state.ufc_view = "home"
if st.session_state.ufc_view == "last_event" and not show_last_event:
    st.session_state.ufc_view = "home"


def open_home():
    st.session_state.ufc_view = "home"


def open_event(event_id: str):
    st.session_state.ufc_view = event_id
    st.session_state.ufc_section = "MAIN CARD"


def open_last_event():
    st.session_state.ufc_view = "last_event"


def select_section(section_name: str):
    st.session_state.ufc_section = section_name


# ---------------------------------------------------------
# 4. PHYSICAL HARDWARE / DOT-MATRIX LED CSS
# ---------------------------------------------------------
st.markdown(
    clean_html(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700;800&family=Doto:wght@600;700;800&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

        .stApp {
            background-color: #090A0C;
        }

        /* Tighten page padding so the unified chassis + button deck fit with zero scrolling */
        .block-container {
            padding-top: 1.15rem !important;
            padding-bottom: 0.75rem !important;
            max-width: 1020px !important;
        }

        .board-stage {
            width: 100%;
            margin: 0 auto 10px auto;
            font-family: 'JetBrains Mono', monospace;
            -webkit-font-smoothing: antialiased;
        }

        /* Unified Matte Anodized Metal Chassis */
        .chassis {
            position: relative;
            background: linear-gradient(168deg, #22262D 0%, #15181D 46%, #0D0F12 100%);
            border: 1px solid #2D323C;
            border-radius: 14px;
            padding: 14px 16px 16px 16px;
            box-shadow:
                inset 0 1px 0 rgba(255, 255, 255, 0.13),
                inset 0 -1px 0 rgba(0, 0, 0, 0.9),
                0 24px 52px rgba(0, 0, 0, 0.82),
                0 5px 14px rgba(0, 0, 0, 0.6);
        }

        .chassis.ppv-chassis {
            border-color: rgba(0, 176, 191, 0.42);
            box-shadow:
                inset 0 1px 0 rgba(0, 224, 240, 0.16),
                inset 0 -1px 0 rgba(0, 0, 0, 0.9),
                0 0 28px rgba(0, 176, 191, 0.14),
                0 24px 52px rgba(0, 0, 0, 0.85);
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
        .screw.tl { top: 9px; left: 9px; }
        .screw.tr { top: 9px; right: 9px; }
        .screw.bl { bottom: 9px; left: 9px; }
        .screw.br { bottom: 9px; right: 9px; }

        /* Top bezel hardware bar */
        .bezel-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0 14px 10px 14px;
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

        /* Recessed Smoked Glass Display Cavity + Front LED Diode Mesh */
        .glass-cavity {
            position: relative;
            background-color: #050607;
            border-radius: 8px;
            border: 1px solid #090A0C;
            box-shadow:
                inset 0 6px 20px rgba(0, 0, 0, 0.98),
                inset 0 0 0 1px rgba(255, 255, 255, 0.04),
                0 1px 0 rgba(255, 255, 255, 0.08);
            overflow: hidden;
        }

        /* Front-layer LED diode pixel mesh */
        .glass-cavity::before {
            content: "";
            position: absolute;
            inset: 0;
            background-image: radial-gradient(rgba(0, 0, 0, 0.52) 0.9px, transparent 0.9px);
            background-size: 3px 3px;
            z-index: 5;
            pointer-events: none;
        }

        /* Smoked glass diagonal surface reflection */
        .glass-cavity::after {
            content: "";
            position: absolute;
            inset: 0;
            background: linear-gradient(
                122deg,
                rgba(255, 255, 255, 0.048) 0%,
                rgba(255, 255, 255, 0.012) 32%,
                transparent 34%
            );
            z-index: 6;
            pointer-events: none;
        }

        /* Hero Area inside Unified Cavity */
        .hero-panel {
            position: relative;
            overflow: hidden;
            border-bottom: 1px solid #13171F;
            background: radial-gradient(circle at 28% 50%, rgba(0, 176, 191, 0.065), transparent 62%);
        }

        .hero-panel.ppv-hero {
            background:
                radial-gradient(circle at 22% 45%, rgba(0, 176, 191, 0.14), transparent 58%),
                linear-gradient(180deg, rgba(0, 176, 191, 0.05) 0%, transparent 100%);
            box-shadow: inset 0 2px 0 rgba(0, 176, 191, 0.45);
        }

        /* Background Fighter Silhouettes / Headshots */
        .portrait-wrap {
            position: absolute;
            inset: 0;
            pointer-events: none;
            z-index: 1;
            overflow: hidden;
        }

        .portrait-img {
            position: absolute;
            bottom: -6px;
            height: 158px;
            width: auto;
            opacity: 0.34;
            filter: contrast(1.15) saturate(0.4);
            -webkit-mask-image: linear-gradient(to bottom, rgba(0, 0, 0, 0.95) 30%, rgba(0, 0, 0, 0) 100%);
            mask-image: linear-gradient(to bottom, rgba(0, 0, 0, 0.95) 30%, rgba(0, 0, 0, 0) 100%);
        }

        .portrait-img.left { left: 8px; }
        .portrait-img.right { left: 260px; }

        .portrait-scrim {
            position: absolute;
            inset: 0;
            background: linear-gradient(
                90deg,
                rgba(5, 6, 7, 0.35) 0%,
                rgba(5, 6, 7, 0.62) 55%,
                rgba(5, 6, 7, 0.94) 74%
            );
            z-index: 2;
            pointer-events: none;
        }

        .hero-grid {
            position: relative;
            z-index: 3;
            display: grid;
            grid-template-columns: minmax(0, 1.75fr) minmax(215px, 1fr);
            align-items: center;
            padding: 18px 24px 16px 24px;
            gap: 20px;
        }

        .hero-left {
            min-width: 0;
        }

        .hero-badges {
            display: flex;
            align-items: center;
            flex-wrap: wrap;
            gap: 8px;
            margin-bottom: 6px;
        }

        .event-tag {
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.16em;
            color: #00B0BF;
            text-shadow: 0 0 10px rgba(0, 176, 191, 0.45);
            text-transform: uppercase;
        }

        .badge-ppv {
            font-size: 0.62rem;
            font-weight: 700;
            letter-spacing: 0.14em;
            padding: 2px 7px;
            border-radius: 3px;
            background: rgba(0, 176, 191, 0.18);
            border: 1px solid rgba(0, 176, 191, 0.65);
            color: #5CE8F5;
            box-shadow: 0 0 10px rgba(0, 176, 191, 0.28);
        }

        .badge-title {
            font-size: 0.62rem;
            font-weight: 700;
            letter-spacing: 0.14em;
            padding: 2px 7px;
            border-radius: 3px;
            background: rgba(244, 241, 234, 0.1);
            border: 1px solid rgba(244, 241, 234, 0.4);
            color: #F4F1EA;
            text-shadow: 0 0 8px rgba(244, 241, 234, 0.35);
        }

        .badge-countdown {
            font-family: 'Doto', 'JetBrains Mono', monospace;
            font-size: 0.74rem;
            font-weight: 800;
            letter-spacing: 0.12em;
            color: #00D2E4;
            text-shadow: 0 0 8px rgba(0, 176, 191, 0.45);
        }

        .badge-countdown.live {
            color: #FF4D43;
            text-shadow: 0 0 10px rgba(255, 59, 48, 0.75);
        }

        .hero-fighters {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: clamp(1.45rem, 3.1vw, 2.55rem);
            font-weight: 800;
            line-height: 1.02;
            letter-spacing: 0.025em;
            color: #F4F1EA;
            text-shadow: 0 2px 12px rgba(0, 0, 0, 0.9), 0 0 14px rgba(244, 241, 234, 0.18);
            text-transform: uppercase;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
            margin: 0 0 5px 0;
        }

        .hero-vs {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.38em;
            font-weight: 600;
            color: #6B7280;
            vertical-align: middle;
            margin: 0 9px;
            letter-spacing: 0.1em;
            text-shadow: none;
        }

        .hero-records {
            display: flex;
            align-items: center;
            gap: 10px;
            font-size: 0.7rem;
            letter-spacing: 0.1em;
            color: #B4BECB;
            margin-bottom: 6px;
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
            font-size: 0.68rem;
            letter-spacing: 0.12em;
            color: #717A87;
            text-transform: uppercase;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        /* Right Side Dot-Matrix Readout */
        .hero-time-col {
            border-left: 1px solid #181C24;
            padding-left: 20px;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: flex-end;
            text-align: right;
            font-variant-numeric: tabular-nums;
            min-width: 0;
        }

        .hero-primary {
            font-family: 'Doto', 'JetBrains Mono', monospace;
            font-size: clamp(1.55rem, 2.5vw, 2.25rem);
            font-weight: 800;
            line-height: 1.02;
            letter-spacing: 0.03em;
            color: #00D2E4;
            text-shadow:
                0 0 14px rgba(0, 176, 191, 0.52),
                0 0 3px rgba(0, 210, 228, 0.7);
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
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.7rem;
            font-weight: 600;
            color: #007C87;
            margin-left: 4px;
            text-shadow: none;
        }

        .hero-secondary {
            margin-top: 6px;
            font-family: 'Doto', 'JetBrains Mono', monospace;
            font-size: 0.92rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            color: #E2E8F0;
            white-space: nowrap;
            text-transform: uppercase;
        }

        .hero-prelims {
            margin-top: 4px;
            font-size: 0.65rem;
            letter-spacing: 0.1em;
            color: #647080;
            white-space: nowrap;
            text-transform: uppercase;
        }

        /* Integrated Recessed Ticker Rail */
        .ticker-rail {
            position: relative;
            z-index: 3;
            background: #030405;
            border-bottom: 1px solid #13171F;
            padding: 6px 0;
            overflow: hidden;
            white-space: nowrap;
            -webkit-mask-image: linear-gradient(90deg, transparent 0%, black 5%, black 95%, transparent 100%);
            mask-image: linear-gradient(90deg, transparent 0%, black 5%, black 95%, transparent 100%);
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
            padding-right: 40px;
            font-family: 'Doto', 'JetBrains Mono', monospace;
            font-size: 0.76rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            color: #9CA3AF;
        }

        .ticker-chunk strong {
            color: #00D2E4;
            text-shadow: 0 0 8px rgba(0, 176, 191, 0.35);
        }

        .ticker-div {
            color: #374151;
            margin: 0 10px;
        }

        @keyframes slow-crawl {
            0% { transform: translateX(0%); }
            100% { transform: translateX(-50%); }
        }

        /* Compact 4-Row Upcoming Slate inside Same Cavity */
        .slate-row {
            position: relative;
            z-index: 3;
            display: grid;
            grid-template-columns: 64px minmax(0, 1fr) auto;
            align-items: center;
            gap: 16px;
            padding: 10px 22px;
            border-bottom: 1px solid #101319;
            font-variant-numeric: tabular-nums;
        }

        .slate-row:last-child {
            border-bottom: none;
        }

        .slate-row.ppv-row {
            background: linear-gradient(90deg, rgba(0, 176, 191, 0.085) 0%, transparent 45%);
            box-shadow: inset 3px 0 0 #00B0BF;
        }

        .date-tile {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            background: #0A0C10;
            border: 1px solid #1A1E26;
            border-radius: 5px;
            padding: 4px 4px;
            box-shadow: inset 0 2px 5px rgba(0, 0, 0, 0.9);
            line-height: 1.05;
        }

        .slate-row.ppv-row .date-tile {
            border-color: rgba(0, 176, 191, 0.45);
        }

        .date-mo {
            font-family: 'Doto', 'JetBrains Mono', monospace;
            font-size: 0.62rem;
            letter-spacing: 0.1em;
            color: #00D2E4;
            font-weight: 800;
        }

        .date-num {
            font-family: 'Doto', 'JetBrains Mono', monospace;
            font-size: 1.08rem;
            font-weight: 800;
            color: #F4F1EA;
            margin-top: 1px;
        }

        .slate-center {
            min-width: 0;
        }

        .slate-matchup {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: clamp(1.05rem, 1.85vw, 1.38rem);
            font-weight: 700;
            letter-spacing: 0.03em;
            color: #F4F1EA;
            line-height: 1.08;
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
            font-size: 0.66rem;
            letter-spacing: 0.1em;
            color: #6B7280;
            margin-top: 2px;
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
            font-family: 'Doto', 'JetBrains Mono', monospace;
            font-size: 0.92rem;
            font-weight: 800;
            color: #D1D5DB;
        }

        .slate-row.ppv-row .slate-time {
            color: #00D2E4;
            text-shadow: 0 0 8px rgba(0, 176, 191, 0.35);
        }

        .slate-wk {
            font-size: 0.6rem;
            letter-spacing: 0.12em;
            color: #525866;
            margin-top: 1px;
        }

        /* Expanded Event Card & Last Event Detail View */
        .detail-header {
            position: relative;
            z-index: 3;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 16px;
            padding: 16px 24px 14px 24px;
            border-bottom: 1px solid #141922;
            background: linear-gradient(180deg, rgba(0, 176, 191, 0.07) 0%, transparent 100%);
        }

        .detail-title {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: 1.75rem;
            font-weight: 800;
            letter-spacing: 0.04em;
            color: #F4F1EA;
            line-height: 1.05;
            text-transform: uppercase;
        }

        .detail-sub {
            font-size: 0.68rem;
            letter-spacing: 0.12em;
            color: #717A87;
            margin-top: 3px;
            text-transform: uppercase;
        }

        .detail-right {
            text-align: right;
            white-space: nowrap;
        }

        .detail-date {
            font-family: 'Doto', 'JetBrains Mono', monospace;
            font-size: 1.1rem;
            font-weight: 800;
            color: #00D2E4;
            text-shadow: 0 0 10px rgba(0, 176, 191, 0.4);
        }

        .detail-times {
            font-size: 0.64rem;
            letter-spacing: 0.1em;
            color: #9CA3AF;
            margin-top: 3px;
        }

        .bout-row {
            position: relative;
            z-index: 3;
            display: grid;
            grid-template-columns: 74px minmax(0, 1fr) 74px;
            align-items: center;
            gap: 14px;
            padding: 11px 24px;
            border-bottom: 1px solid #101319;
        }

        .bout-row:last-child {
            border-bottom: none;
        }

        .bout-row.title-bout {
            background: linear-gradient(90deg, rgba(0, 176, 191, 0.1) 0%, transparent 55%);
            box-shadow: inset 3px 0 0 #00B0BF;
        }

        .bout-wt {
            font-family: 'Doto', 'JetBrains Mono', monospace;
            font-size: 0.74rem;
            font-weight: 800;
            color: #00D2E4;
            letter-spacing: 0.06em;
        }

        .bout-center {
            min-width: 0;
        }

        .bout-fighters {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: clamp(1.05rem, 1.9vw, 1.4rem);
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
            letter-spacing: 0.09em;
            color: #717A87;
            margin-top: 2px;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .bout-rds {
            text-align: right;
            font-family: 'Doto', 'JetBrains Mono', monospace;
            font-size: 0.74rem;
            font-weight: 800;
            color: #9CA3AF;
            white-space: nowrap;
        }

        .bout-rds.title-rds {
            color: #F4F1EA;
        }

        .result-winner {
            color: #00D2E4;
            text-shadow: 0 0 8px rgba(0, 176, 191, 0.35);
        }

        .result-loser {
            color: #717A87;
        }

        .result-finish {
            text-align: right;
            font-family: 'Doto', 'JetBrains Mono', monospace;
            font-size: 0.82rem;
            font-weight: 800;
            color: #00D2E4;
            white-space: nowrap;
        }

        .result-detail {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.62rem;
            color: #6B7280;
            margin-top: 2px;
        }

        .empty-section {
            position: relative;
            z-index: 3;
            padding: 40px 24px;
            text-align: center;
            font-family: 'Doto', 'JetBrains Mono', monospace;
            font-size: 0.9rem;
            letter-spacing: 0.14em;
            color: #525866;
        }

        /* Tactile Matte Hardware Button Deck Below Chassis */
        div[data-testid="stHorizontalBlock"] {
            gap: 0.45rem !important;
        }

        .stButton > button {
            background: linear-gradient(180deg, #1E2229 0%, #13161B 100%) !important;
            color: #B4BECB !important;
            border: 1px solid #2B303A !important;
            border-radius: 7px !important;
            font-family: 'JetBrains Mono', monospace !important;
            font-size: 0.72rem !important;
            font-weight: 700 !important;
            letter-spacing: 0.1em !important;
            text-transform: uppercase !important;
            padding: 0.55rem 0.4rem !important;
            min-height: 2.55rem !important;
            box-shadow:
                inset 0 1px 0 rgba(255, 255, 255, 0.1),
                0 3px 0 #090B0E,
                0 5px 10px rgba(0, 0, 0, 0.6) !important;
            transition: all 0.12s ease !important;
        }

        .stButton > button:hover {
            border-color: rgba(0, 176, 191, 0.6) !important;
            color: #F4F1EA !important;
        }

        .stButton > button:active {
            transform: translateY(2px) !important;
            box-shadow:
                inset 0 2px 5px rgba(0, 0, 0, 0.85),
                0 1px 0 #090B0E !important;
        }

        .stButton > button[kind="primary"],
        .stButton > button[data-testid="stBaseButton-primary"] {
            background: linear-gradient(180deg, #162B30 0%, #0E1B1E 100%) !important;
            color: #5CE8F5 !important;
            border-color: #00B0BF !important;
            box-shadow:
                inset 0 1px 0 rgba(92, 232, 245, 0.35),
                0 0 14px rgba(0, 176, 191, 0.25),
                0 3px 0 #071012 !important;
        }

        @media (max-width: 720px) {
            .hero-grid {
                grid-template-columns: 1fr;
                padding: 16px 18px;
                gap: 14px;
            }
            .hero-time-col {
                border-left: none;
                border-top: 1px solid #181C24;
                padding-left: 0;
                padding-top: 12px;
                align-items: flex-start;
                text-align: left;
            }
            .portrait-img.right { left: 160px; }
            .slate-row {
                grid-template-columns: 56px minmax(0, 1fr);
                padding: 10px 16px;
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
# 5. RENDER FUNCTIONS
# ---------------------------------------------------------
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


def render_home_screen():
    hero = upcoming[0]
    slate = upcoming[1:5]
    countdown_text, is_live_now, is_fight_day = get_countdown_label(hero, today)

    fa = hero["fighter_a"]
    fb = hero["fighter_b"]
    img_a = fa.get("img") or SILHOUETTE_LEFT
    img_b = fb.get("img") or SILHOUETTE_RIGHT

    chassis_cls = "chassis ppv-chassis" if hero.get("is_ppv") else "chassis"
    hero_cls = "hero-panel ppv-hero" if hero.get("is_ppv") else "hero-panel"
    pilot_cls = "pilot-led live" if is_live_now else "pilot-led"
    pilot_label = "LIVE NOW" if is_live_now else ("LIVE FEED" if is_live_feed else "DEMO FEED")
    sync_label = f"SYNC {last_synced}"

    badges_html = f'<span class="event-tag">{hero["event"]}</span>'
    if hero.get("is_ppv"):
        badges_html += '<span class="badge-ppv">PPV</span>'
    if hero.get("is_title"):
        badges_html += '<span class="badge-title">TITLE BOUT</span>'
    cd_cls = "badge-countdown live" if is_live_now else "badge-countdown"
    badges_html += f'<span class="{cd_cls}">&bull; {countdown_text}</span>'

    # Dynamic Date / Time prominence swap on Fight Day or Live state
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

    ticker_html = build_ticker_html(upcoming, custom_ticker)

    slate_rows = []
    for ev in slate:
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

    html = f"""
    <div class="board-stage">
        <div class="{chassis_cls}">
            <span class="screw tl"></span>
            <span class="screw tr"></span>
            <span class="screw bl"></span>
            <span class="screw br"></span>

            <div class="bezel-bar">
                <div>{sync_label}</div>
                <div class="pilot-group">
                    <span class="{pilot_cls}"></span>
                    <span>{pilot_label}</span>
                </div>
            </div>

            <div class="glass-cavity">
                <div class="{hero_cls}">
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
                        </div>
                    </div>
                </div>

                <div class="ticker-rail">
                    <div class="ticker-track">{ticker_html}</div>
                </div>

                {"".join(slate_rows)}
            </div>
        </div>
    </div>
    """
    st.markdown(clean_html(html), unsafe_allow_html=True)

    # Single row of tactile hardware keys underneath chassis
    btn_count = len(upcoming) + (1 if show_last_event else 0)
    cols = st.columns(btn_count)
    for idx, ev in enumerate(upcoming):
        label = f'{ev["short_name"]} · {ev["month"]} {ev["day"]}'
        btn_type = "primary" if idx == 0 else "secondary"
        cols[idx].button(
            label,
            key=f"btn_ev_{ev['id']}",
            type=btn_type,
            use_container_width=True,
            on_click=open_event,
            args=(ev["id"],),
        )
    if show_last_event:
        cols[-1].button(
            "LAST EVENT",
            key="btn_last_event",
            type="secondary",
            use_container_width=True,
            on_click=open_last_event,
        )


def render_event_detail(ev: dict):
    active_sec = st.session_state.ufc_section
    bouts = ev.get("card", {}).get(active_sec, [])
    countdown_text, is_live_now, _ = get_countdown_label(ev, today)

    chassis_cls = "chassis ppv-chassis" if ev.get("is_ppv") else "chassis"
    pilot_cls = "pilot-led live" if is_live_now else "pilot-led"
    ppv_badge = '<span class="badge-ppv" style="margin-left:8px;vertical-align:middle;">PPV</span>' if ev.get("is_ppv") else ""
    tz = ev.get("timezone", "")

    bouts_html = []
    if bouts:
        for b in bouts[:6]:
            row_cls = "bout-row title-bout" if b.get("title") else "bout-row"
            rds_cls = "bout-rds title-rds" if b.get("title") else "bout-rds"
            rds_text = "TITLE · 5R" if b.get("title") else b.get("rds", "3 RDS")
            bouts_html.append(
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
        body_html = "".join(bouts_html)
    else:
        body_html = f'<div class="empty-section">{active_sec} BOUTS TO BE ANNOUNCED</div>'

    html = f"""
    <div class="board-stage">
        <div class="{chassis_cls}">
            <span class="screw tl"></span>
            <span class="screw tr"></span>
            <span class="screw bl"></span>
            <span class="screw br"></span>

            <div class="bezel-bar">
                <div>{ev["event"]} // {active_sec}</div>
                <div class="pilot-group">
                    <span class="{pilot_cls}"></span>
                    <span>{countdown_text}</span>
                </div>
            </div>

            <div class="glass-cavity">
                <div class="detail-header">
                    <div>
                        <div class="detail-title">{ev["event"]}{ppv_badge}</div>
                        <div class="detail-sub">{ev.get("location", "TBA")}</div>
                    </div>
                    <div class="detail-right">
                        <div class="detail-date">{ev["weekday"]} {ev["month"]} {ev["day"]}</div>
                        <div class="detail-times">MAIN {ev["main_card_time"]} · PRELIM {ev.get("prelim_time", "TBA")} · EARLY {ev.get("early_prelim_time", "TBA")} {tz}</div>
                    </div>
                </div>
                {body_html}
            </div>
        </div>
    </div>
    """
    st.markdown(clean_html(html), unsafe_allow_html=True)

    # Nested card hardware button deck
    cols = st.columns([1, 1.4, 1.4, 1.4])
    cols[0].button("BACK", key="btn_back_ev", type="secondary", use_container_width=True, on_click=open_home)
    for i, sec in enumerate(["MAIN CARD", "PRELIMS", "EARLY PRELIMS"], start=1):
        count = len(ev.get("card", {}).get(sec, []))
        sec_label = f"{sec} ({count})" if count else sec
        cols[i].button(
            sec_label,
            key=f"btn_sec_{sec}",
            type="primary" if active_sec == sec else "secondary",
            use_container_width=True,
            on_click=select_section,
            args=(sec,),
        )


def render_last_event_screen(ev: dict):
    results = ev.get("results", [])
    rows = []
    for res in results[:6]:
        row_cls = "bout-row title-bout" if res.get("main") else "bout-row"
        rows.append(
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

    body_html = "".join(rows) if rows else '<div class="empty-section">NO RESULTS RECORDED</div>'

    html = f"""
    <div class="board-stage">
        <div class="chassis">
            <span class="screw tl"></span>
            <span class="screw tr"></span>
            <span class="screw bl"></span>
            <span class="screw br"></span>

            <div class="bezel-bar">
                <div>RECENT RESULTS // 48H WINDOW</div>
                <div class="pilot-group">
                    <span class="pilot-led"></span>
                    <span>FINAL</span>
                </div>
            </div>

            <div class="glass-cavity">
                <div class="detail-header">
                    <div>
                        <div class="detail-title">{ev["event"]}</div>
                        <div class="detail-sub">{ev.get("location", "TBA")}</div>
                    </div>
                    <div class="detail-right">
                        <div class="detail-date">{ev["weekday"]} {ev["month"]} {ev["day"]}</div>
                        <div class="detail-times">OFFICIAL MAIN CARD RESULTS</div>
                    </div>
                </div>
                {body_html}
            </div>
        </div>
    </div>
    """
    st.markdown(clean_html(html), unsafe_allow_html=True)

    cols = st.columns([1, 4])
    cols[0].button("BACK", key="btn_back_last", type="secondary", use_container_width=True, on_click=open_home)


# ---------------------------------------------------------
# 6. ROUTER
# ---------------------------------------------------------
current_view = st.session_state.ufc_view
if current_view == "home":
    render_home_screen()
elif current_view == "last_event" and show_last_event:
    render_last_event_screen(last_event)
elif current_view in event_map:
    render_event_detail(event_map[current_view])
else:
    render_home_screen()
