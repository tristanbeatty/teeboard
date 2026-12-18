from datetime import date, datetime
import json
from pathlib import Path
from zoneinfo import ZoneInfo
import streamlit as st


# ---------------------------------------------------------
# 1. HELPERS & DATA LOADING
# ---------------------------------------------------------
def clean_html(html: str) -> str:
    """Strip leading indentation so Markdown never treats HTML as a code block."""
    return "\n".join(line.strip() for line in html.splitlines() if line.strip())


def get_today_local() -> date:
    try:
        return datetime.now(ZoneInfo("America/Chicago")).date()
    except Exception:
        return date.today()


def is_event_today(ev: dict, today: date) -> bool:
    iso_val = ev.get("iso_date")
    if iso_val:
        try:
            return date.fromisoformat(str(iso_val)[:10]) == today
        except ValueError:
            pass
    return False


def load_ufc_data():
    data_path = Path("data/ufc_upcoming.json")
    if data_path.exists():
        try:
            data = json.loads(data_path.read_text(encoding="utf-8"))
            if isinstance(data, list) and len(data) > 0:
                return data, True
        except Exception:
            pass

    sample_events = [
        {
            "event": "UFC 324",
            "short_name": "UFC 324",
            "iso_date": "2026-12-26",
            "date": "SAT, DEC 26",
            "month": "DEC",
            "day": "26",
            "weekday": "SAT",
            "main_card_time": "9:00 PM",
            "timezone": "CST",
            "prelim_time": "7:00 PM",
            "location": "T-MOBILE ARENA · LAS VEGAS",
            "fighter_a": "FIGHTER A",
            "fighter_b": "FIGHTER B",
            "main_event": "FIGHTER A vs FIGHTER B",
        },
        {
            "event": "UFC FIGHT NIGHT",
            "short_name": "UFC FN",
            "iso_date": "2027-01-09",
            "date": "SAT, JAN 09",
            "month": "JAN",
            "day": "09",
            "weekday": "SAT",
            "main_card_time": "6:00 PM",
            "timezone": "CST",
            "prelim_time": "3:00 PM",
            "location": "APEX · LAS VEGAS",
            "fighter_a": "FIGHTER E",
            "fighter_b": "FIGHTER F",
            "main_event": "FIGHTER E vs FIGHTER F",
        },
        {
            "event": "UFC 325",
            "short_name": "UFC 325",
            "iso_date": "2027-01-23",
            "date": "SAT, JAN 23",
            "month": "JAN",
            "day": "23",
            "weekday": "SAT",
            "main_card_time": "9:00 PM",
            "timezone": "CST",
            "prelim_time": "7:00 PM",
            "location": "LOCATION TBA",
            "fighter_a": "FIGHTER I",
            "fighter_b": "FIGHTER J",
            "main_event": "FIGHTER I vs FIGHTER J",
        },
    ]
    return sample_events, False


def split_matchup(ev: dict):
    if ev.get("fighter_a") and ev.get("fighter_b"):
        return ev["fighter_a"], ev["fighter_b"]
    text = ev.get("main_event", "TBA vs TBA")
    if " vs " in text.lower():
        idx = text.lower().index(" vs ")
        return text[:idx].strip(), text[idx + 4 :].strip()
    return text, ""


def parse_date_parts(ev: dict):
    if ev.get("month") and ev.get("day"):
        return ev.get("weekday", ""), ev["month"], ev["day"]
    raw = ev.get("date", "TBA").replace(",", "").split()
    if len(raw) >= 3:
        return raw[0], raw[1], raw[2]
    if len(raw) == 2:
        return "", raw[0], raw[1]
    return "", raw[0] if raw else "TBA", ""


today = get_today_local()
events, is_live = load_ufc_data()
next_event = events[0]
next_a, next_b = split_matchup(next_event)
next_wk, next_mo, next_day = parse_date_parts(next_event)
next_is_today = is_event_today(next_event, today)

# ---------------------------------------------------------
# 2. PHYSICAL HARDWARE / LED BOARD CSS (MAKITA TEAL)
# ---------------------------------------------------------
st.markdown(
    clean_html(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700;800&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

        .stApp {
            background-color: #0B0C0E;
        }

        .board-stage {
            max-width: 960px;
            margin: 6px auto 24px auto;
            font-family: 'JetBrains Mono', monospace;
            -webkit-font-smoothing: antialiased;
        }

        /* Outer Anodized Metal Chassis */
        .chassis {
            position: relative;
            background: linear-gradient(165deg, #21242A 0%, #15171B 48%, #0E1013 100%);
            border: 1px solid #2D313A;
            border-radius: 14px;
            padding: 18px 20px 20px 20px;
            box-shadow:
                inset 0 1px 0 rgba(255, 255, 255, 0.12),
                inset 0 -1px 0 rgba(0, 0, 0, 0.85),
                0 26px 55px rgba(0, 0, 0, 0.78),
                0 6px 16px rgba(0, 0, 0, 0.55);
            margin-bottom: 20px;
        }

        /* Corner fasteners */
        .screw {
            position: absolute;
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: radial-gradient(circle at 35% 35%, #3B404B 0%, #17191E 65%, #0A0B0D 100%);
            box-shadow:
                inset 0 1px 1px rgba(0, 0, 0, 0.9),
                0 1px 0 rgba(255, 255, 255, 0.08);
        }
        .screw.tl { top: 10px; left: 10px; }
        .screw.tr { top: 10px; right: 10px; }
        .screw.bl { bottom: 10px; left: 10px; }
        .screw.br { bottom: 10px; right: 10px; }

        /* Top bezel status strip */
        .bezel-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0 14px 12px 14px;
            font-size: 0.68rem;
            letter-spacing: 0.2em;
            color: #6B7280;
            text-transform: uppercase;
            text-shadow: 0 -1px 0 rgba(0, 0, 0, 0.9), 0 1px 0 rgba(255, 255, 255, 0.05);
            user-select: none;
        }

        .bezel-bar.right-only {
            justify-content: flex-end;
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
            background: radial-gradient(circle at 35% 35%, #FF8A80 0%, #FF3B30 55%, #7F1D1D 100%);
            box-shadow:
                0 0 0 2px #0B0C0E,
                0 0 8px rgba(255, 59, 48, 0.75);
        }

        .pilot-led.standby {
            background: radial-gradient(circle at 35% 35%, #7BEAF4 0%, #00B0BF 55%, #004E56 100%);
            box-shadow:
                0 0 0 2px #0B0C0E,
                0 0 8px rgba(0, 176, 191, 0.7);
        }

        /* Recessed Smoked Glass Display Cavity */
        .glass-cavity {
            position: relative;
            background-color: #050607;
            background-image:
                radial-gradient(rgba(255, 255, 255, 0.032) 1px, transparent 1px);
            background-size: 4px 4px;
            border-radius: 8px;
            border: 1px solid #090A0C;
            box-shadow:
                inset 0 6px 18px rgba(0, 0, 0, 0.98),
                inset 0 0 0 1px rgba(255, 255, 255, 0.035),
                0 1px 0 rgba(255, 255, 255, 0.08);
            overflow: hidden;
        }

        .glass-cavity::after {
            content: "";
            position: absolute;
            inset: 0;
            background: linear-gradient(
                122deg,
                rgba(255, 255, 255, 0.045) 0%,
                rgba(255, 255, 255, 0.012) 34%,
                transparent 36%
            );
            pointer-events: none;
        }

        /* Hero Split Display */
        .hero-grid {
            display: grid;
            grid-template-columns: minmax(0, 1.75fr) minmax(220px, 1fr);
            align-items: center;
            padding: 28px 30px;
            gap: 24px;
            position: relative;
            z-index: 1;
        }

        .hero-left {
            min-width: 0;
        }

        .event-tag {
            display: inline-block;
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.16em;
            color: #00B0BF;
            text-shadow: 0 0 10px rgba(0, 176, 191, 0.35);
            margin-bottom: 10px;
            text-transform: uppercase;
        }

        .hero-fighters {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: clamp(1.5rem, 3.2vw, 2.75rem);
            font-weight: 800;
            line-height: 1.05;
            letter-spacing: 0.025em;
            color: #F4F1EA;
            text-shadow: 0 0 14px rgba(244, 241, 234, 0.16);
            text-transform: uppercase;
            margin: 0 0 12px 0;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .hero-vs {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.4em;
            font-weight: 600;
            color: #6B7280;
            vertical-align: middle;
            margin: 0 10px;
            letter-spacing: 0.1em;
            text-shadow: none;
        }

        .hero-location {
            font-size: 0.76rem;
            letter-spacing: 0.12em;
            color: #6B7280;
            text-transform: uppercase;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        /* Right Side Date / Time Block (Dynamic Emphasis) */
        .hero-time-col {
            border-left: 1px solid #181B21;
            padding-left: 26px;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: flex-end;
            text-align: right;
            font-variant-numeric: tabular-nums;
            min-width: 0;
        }

        .hero-primary {
            font-size: clamp(1.65rem, 2.6vw, 2.35rem);
            font-weight: 700;
            line-height: 1.05;
            letter-spacing: -0.01em;
            color: #00B0BF;
            text-shadow:
                0 0 16px rgba(0, 176, 191, 0.42),
                0 0 3px rgba(0, 176, 191, 0.55);
            white-space: nowrap;
            text-transform: uppercase;
        }

        .hero-tz {
            font-size: 0.78rem;
            font-weight: 600;
            color: #007C87;
            margin-left: 4px;
            letter-spacing: 0.08em;
            text-shadow: none;
        }

        .hero-secondary {
            margin-top: 8px;
            font-size: 0.92rem;
            font-weight: 600;
            letter-spacing: 0.12em;
            color: #CBD5E1;
            white-space: nowrap;
            text-transform: uppercase;
        }

        .hero-secondary-tz {
            font-size: 0.74rem;
            color: #6B7280;
            margin-left: 3px;
        }

        .hero-prelims {
            margin-top: 5px;
            font-size: 0.72rem;
            letter-spacing: 0.12em;
            color: #5B6370;
            white-space: nowrap;
            text-transform: uppercase;
        }

        /* Integrated Recessed Ticker Strip */
        .ticker-rail {
            margin-top: 14px;
            position: relative;
            background: #040506;
            border-radius: 5px;
            border: 1px solid #090A0C;
            box-shadow:
                inset 0 3px 10px rgba(0, 0, 0, 0.95),
                0 1px 0 rgba(255, 255, 255, 0.07);
            padding: 9px 0;
            overflow: hidden;
            white-space: nowrap;
            -webkit-mask-image: linear-gradient(90deg, transparent 0%, black 6%, black 94%, transparent 100%);
            mask-image: linear-gradient(90deg, transparent 0%, black 6%, black 94%, transparent 100%);
        }

        .ticker-track {
            display: inline-block;
            white-space: nowrap;
            animation: slow-crawl 36s linear infinite;
        }

        .ticker-track:hover {
            animation-play-state: paused;
        }

        .ticker-chunk {
            display: inline-block;
            padding-right: 44px;
            font-size: 0.76rem;
            letter-spacing: 0.1em;
            color: #9CA3AF;
        }

        .ticker-chunk strong {
            color: #00B0BF;
            font-weight: 600;
            text-shadow: 0 0 8px rgba(0, 176, 191, 0.3);
        }

        .ticker-div {
            color: #374151;
            margin: 0 12px;
        }

        @keyframes slow-crawl {
            0% { transform: translateX(0%); }
            100% { transform: translateX(-50%); }
        }

        /* Lower Module: Scannable Slate */
        .slate-row {
            display: grid;
            grid-template-columns: 82px minmax(0, 1fr) auto;
            align-items: center;
            gap: 20px;
            padding: 18px 26px;
            border-bottom: 1px solid #12151B;
            position: relative;
            z-index: 1;
            transition: background-color 0.15s ease;
            font-variant-numeric: tabular-nums;
        }

        .slate-row:last-child {
            border-bottom: none;
        }

        .slate-row:hover {
            background-color: rgba(0, 176, 191, 0.045);
        }

        .date-tile {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            background: #0B0D11;
            border: 1px solid #1A1E26;
            border-radius: 5px;
            padding: 7px 6px;
            box-shadow: inset 0 2px 6px rgba(0, 0, 0, 0.85);
            line-height: 1.1;
        }

        .date-tile.today-tile {
            border-color: rgba(0, 176, 191, 0.45);
        }

        .date-mo {
            font-size: 0.64rem;
            letter-spacing: 0.16em;
            color: #00B0BF;
            font-weight: 700;
        }

        .date-num {
            font-size: 1.25rem;
            font-weight: 700;
            color: #F4F1EA;
            margin-top: 2px;
        }

        .slate-center {
            min-width: 0;
        }

        .slate-matchup {
            font-family: 'Barlow Condensed', sans-serif;
            font-size: clamp(1.1rem, 2.1vw, 1.55rem);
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
            font-size: 0.48em;
            color: #525866;
            margin: 0 7px;
            vertical-align: middle;
        }

        .slate-sub {
            font-size: 0.72rem;
            letter-spacing: 0.1em;
            color: #6B7280;
            margin-top: 4px;
            text-transform: uppercase;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .slate-sub strong {
            color: #9CA3AF;
            font-weight: 600;
        }

        .slate-time-col {
            text-align: right;
            white-space: nowrap;
        }

        .slate-time {
            font-size: 0.95rem;
            font-weight: 600;
            color: #CBD5E1;
        }

        .slate-time.today-highlight {
            font-size: 1.08rem;
            font-weight: 700;
            color: #00B0BF;
            text-shadow: 0 0 10px rgba(0, 176, 191, 0.35);
        }

        .slate-tz {
            font-size: 0.68rem;
            color: #6B7280;
            margin-left: 3px;
        }

        .slate-time.today-highlight .slate-tz {
            color: #007C87;
        }

        .slate-wk {
            font-size: 0.66rem;
            letter-spacing: 0.14em;
            color: #525866;
            margin-top: 3px;
        }

        .slate-wk.today-wk {
            color: #00B0BF;
            font-weight: 700;
        }

        @media (max-width: 720px) {
            .hero-grid {
                grid-template-columns: 1fr;
                padding: 22px 20px;
                gap: 18px;
            }
            .hero-time-col {
                border-left: none;
                border-top: 1px solid #181B21;
                padding-left: 0;
                padding-top: 16px;
                align-items: flex-start;
                text-align: left;
            }
            .slate-row {
                grid-template-columns: 68px minmax(0, 1fr);
                padding: 16px 18px;
                gap: 14px;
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
# 3. BUILD TICKER & BOARD HTML
# ---------------------------------------------------------
ticker_parts = []
for ev in events:
    tz = ev.get("timezone", "")
    tz_str = f" {tz}" if tz else ""
    ticker_parts.append(
        f'<span class="ticker-chunk">'
        f'<strong>{ev["short_name"]}</strong>'
        f'<span class="ticker-div">/</span>'
        f'{ev["main_event"]}'
        f'<span class="ticker-div">&bull;</span>'
        f'{ev["date"]} &middot; {ev["main_card_time"]}{tz_str}'
        f'</span>'
    )
ticker_html = "".join(ticker_parts) * 2

pilot_class = "pilot-led" if is_live else "pilot-led standby"
pilot_text = "LIVE FEED" if is_live else "DEMO FEED"

next_tz = next_event.get("timezone", "")
hero_matchup_html = (
    f'{next_a}<span class="hero-vs">VS</span>{next_b}' if next_b else next_a
)

# Swap Date and Time emphasis automatically on Fight Day
if next_is_today:
    tz_span = f'<span class="hero-tz">{next_tz}</span>' if next_tz else ""
    hero_primary_html = f'{next_event["main_card_time"]}{tz_span}'
    hero_secondary_html = f"TODAY &middot; {next_mo} {next_day}"
else:
    tz_span = f'<span class="hero-secondary-tz">{next_tz}</span>' if next_tz else ""
    hero_primary_html = f"{next_wk} {next_mo} {next_day}".strip()
    hero_secondary_html = f'MAIN {next_event["main_card_time"]}{tz_span}'

rows_html = []
for ev in events:
    fa, fb = split_matchup(ev)
    wk, mo, dy = parse_date_parts(ev)
    tz = ev.get("timezone", "")
    tz_html = f'<span class="slate-tz">{tz}</span>' if tz else ""
    matchup_html = f'{fa}<span class="slate-vs">VS</span>{fb}' if fb else fa
    row_today = is_event_today(ev, today)

    tile_cls = "date-tile today-tile" if row_today else "date-tile"
    time_cls = "slate-time today-highlight" if row_today else "slate-time"
    wk_cls = "slate-wk today-wk" if row_today else "slate-wk"
    wk_label = "TODAY · MAIN CARD" if row_today else f"{wk} MAIN CARD"

    rows_html.append(
        f"""
        <div class="slate-row">
            <div class="{tile_cls}">
                <div class="date-mo">{mo}</div>
                <div class="date-num">{dy}</div>
            </div>
            <div class="slate-center">
                <div class="slate-matchup">{matchup_html}</div>
                <div class="slate-sub"><strong>{ev["event"]}</strong> &middot; {ev.get("location", "TBA")}</div>
            </div>
            <div class="slate-time-col">
                <div class="{time_cls}">{ev["main_card_time"]}{tz_html}</div>
                <div class="{wk_cls}">{wk_label}</div>
            </div>
        </div>
        """
    )

rows_block = "".join(rows_html)

board_html = f"""
<div class="board-stage">
    <div class="chassis">
        <span class="screw tl"></span>
        <span class="screw tr"></span>
        <span class="screw bl"></span>
        <span class="screw br"></span>

        <div class="bezel-bar right-only">
            <div class="pilot-group">
                <span class="{pilot_class}"></span>
                <span>{pilot_text}</span>
            </div>
        </div>

        <div class="glass-cavity">
            <div class="hero-grid">
                <div class="hero-left">
                    <div class="event-tag">{next_event["event"]}</div>
                    <div class="hero-fighters">{hero_matchup_html}</div>
                    <div class="hero-location">{next_event.get("location", "TBA")}</div>
                </div>
                <div class="hero-time-col">
                    <div class="hero-primary">{hero_primary_html}</div>
                    <div class="hero-secondary">{hero_secondary_html}</div>
                    <div class="hero-prelims">PRELIMS {next_event.get("prelim_time", "TBA")}</div>
                </div>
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
            <div>MAIN CARD</div>
        </div>

        <div class="glass-cavity">
            {rows_block}
        </div>
    </div>
</div>
"""

st.markdown(clean_html(board_html), unsafe_allow_html=True)
