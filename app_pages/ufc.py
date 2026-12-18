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
    """Generate a subtle studio-lit fighter silhouette until live headshot URLs are connected."""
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


def get_countdown_label(ev: dict, today: date) -> tuple[str, bool]:
    """Return (countdown_text, is_live_now)."""
    if str(ev.get("status", "")).upper() == "LIVE":
        return "LIVE NOW", True
    ev_date = parse_iso_date(ev.get("iso_date", ""))
    if not ev_date:
        return "SCHEDULED", False
    delta = (ev_date - today).days
    if delta == 0:
        return "FIGHT NIGHT", False
    if delta == 1:
        return "TOMORROW", False
    if delta > 1:
        return f"IN {delta} DAYS", False
    return "COMPLETED", False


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
                ],
                "PRELIMS": [
                    {"a": "FN PRELIM A", "a_meta": "NR · 10-2", "b": "FN PRELIM B", "b_meta": "NR · 12-4", "wt": "145 LB", "title": False, "rds": "3 RDS"},
                    {"a": "FN PRELIM C", "a_meta": "NR · 9-1", "b": "FN PRELIM D", "b_meta": "NR · 8-2", "wt": "135 LB", "title": False, "rds": "3 RDS"},
                ],
                "EARLY PRELIMS": [
                    {"a": "FN EARLY A", "a_meta": "NR · 
