import json
from pathlib import Path
import streamlit as st

# ---------------------------------------------------------
# 1. LOAD DATA (reads data/ufc_upcoming.json if present)
# ---------------------------------------------------------
def load_ufc_data():
    data_path = Path("data/ufc_upcoming.json")
    if data_path.exists():
        try:
            data = json.loads(data_path.read_text(encoding="utf-8"))
            if isinstance(data, list) and len(data) > 0:
                return data, True
        except Exception:
            pass

    # Placeholder schedule until API feed is connected
    sample_events = [
        {
            "event": "UFC 324: MAIN CARD",
            "short_name": "UFC 324",
            "status": "UPCOMING",
            "date": "SAT, DEC 26, 2026",
            "main_card_time": "9:00 PM CST",
            "prelim_time": "7:00 PM CST",
            "location": "T-MOBILE ARENA // LAS VEGAS, NV",
            "main_event": "FIGHTER A vs FIGHTER B",
            "co_main": "FIGHTER C vs FIGHTER D",
            "weight_class": "LIGHTWEIGHT",
            "rounds": "5 RDS",
        },
        {
            "event": "UFC FIGHT NIGHT: VEGAS",
            "short_name": "UFC FN",
            "status": "SCHEDULED",
            "date": "SAT, JAN 09, 2027",
            "main_card_time": "6:00 PM CST",
            "prelim_time": "3:00 PM CST",
            "location": "APEX // LAS VEGAS, NV",
            "main_event": "FIGHTER E vs FIGHTER F",
            "co_main": "FIGHTER G vs FIGHTER H",
            "weight_class": "WELTERWEIGHT",
            "rounds": "5 RDS",
        },
        {
            "event": "UFC 325: PAY-PER-VIEW",
            "short_name": "UFC 325",
            "status": "SCHEDULED",
            "date": "SAT, JAN 23, 2027",
            "main_card_time": "9:00 PM CST",
            "prelim_time": "7:00 PM CST",
            "location": "TBA",
            "main_event": "FIGHTER I vs FIGHTER J",
            "co_main": "FIGHTER K vs FIGHTER L",
            "weight_class": "MIDDLEWEIGHT",
            "rounds": "5 RDS",
        },
    ]
    return sample_events, False


events, is_live = load_ufc_data()
next_event = events[0]

# ---------------------------------------------------------
# 2. LED BOARD / TICKER CSS
# ---------------------------------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700;800&display=swap');

    .led-wrapper {
        font-family: 'JetBrains Mono', monospace;
        color: #E2E8F0;
    }

    /* Scrolling Marquee Ticker */
    .ticker-container {
        width: 100%;
        overflow: hidden;
        background: #0A0C0F;
        border: 1px solid #1E293B;
        border-top: 2px solid #00A8B5;
        border-radius: 6px;
        padding: 10px 0;
        margin-bottom: 18px;
        box-shadow: inset 0 0 18px rgba(0, 0, 0, 0.9);
        white-space: nowrap;
        position: relative;
    }

    .ticker-track {
        display: inline-block;
        white-space: nowrap;
        animation: ticker-scroll 28s linear infinite;
    }

    .ticker-track:hover {
        animation-play-state: paused;
    }

    .ticker-item {
        display: inline-block;
        padding-right: 48px;
        font-size: 0.85rem;
        letter-spacing: 0.08em;
        color: #CBD5E1;
    }

    .ticker-badge {
        color: #00E5F5;
        font-weight: 700;
        margin-right: 8px;
    }

    .ticker-sep {
        color: #475569;
        margin-left: 14px;
    }

    @keyframes ticker-scroll {
        0% { transform: translateX(0%); }
        100% { transform: translateX(-50%); }
    }

    /* Hero LED Display Board */
    .led-hero {
        background:
            radial-gradient(rgba(0, 168, 181, 0.06) 1px, transparent 1px),
            linear-gradient(180deg, #0D1117 0%, #07090C 100%);
        background-size: 6px 6px, 100% 100%;
        border: 1px solid #1E293B;
        border-left: 4px solid #00A8B5;
        border-radius: 8px;
        padding: 24px 28px;
        margin-bottom: 22px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.55);
    }

    .led-topbar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 10px;
        margin-bottom: 14px;
        font-size: 0.78rem;
        letter-spacing: 0.14em;
        color: #94A3B8;
    }

    .led-status {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        color: #00E5F5;
        font-weight: 700;
    }

    .led-dot {
        width: 8px;
        height: 8px;
        background-color: #00E5F5;
        border-radius: 50%;
        box-shadow: 0 0 8px #00E5F5;
        animation: pulse-dot 1.8s ease-in-out infinite;
    }

    @keyframes pulse-dot {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.35; }
    }

    .led-event-title {
        font-size: 1.9rem;
        font-weight: 800;
        letter-spacing: 0.04em;
        color: #F8FAFC;
        margin: 0 0 6px 0;
        line-height: 1.2;
    }

    .led-matchup {
        font-size: 1.2rem;
        font-weight: 700;
        color: #F59E0B;
        letter-spacing: 0.05em;
        margin-bottom: 18px;
    }

    .led-meta-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
        gap: 12px;
        border-top: 1px dashed #1E293B;
        padding-top: 16px;
    }

    .led-meta-cell {
        background: rgba(15, 23, 42, 0.7);
        border: 1px solid #1E293B;
        border-radius: 5px;
        padding: 10px 14px;
    }

    .led-label {
        font-size: 0.68rem;
        color: #64748B;
        letter-spacing: 0.12em;
        margin-bottom: 4px;
    }

    .led-value {
        font-size: 0.92rem;
        font-weight: 700;
        color: #E2E8F0;
    }

    /* Schedule Board Rows */
    .board-header {
        font-size: 0.75rem;
        letter-spacing: 0.16em;
        color: #64748B;
        margin: 20px 0 10px 4px;
        font-weight: 700;
    }

    .board-row {
        display: grid;
        grid-template-columns: 1.2fr 2fr 1.6fr 1fr;
        gap: 12px;
        align-items: center;
        background: #0B0E14;
        border: 1px solid #1E293B;
        border-radius: 6px;
        padding: 14px 18px;
        margin-bottom: 8px;
        transition: border-color 0.2s ease;
    }

    .board-row:hover {
        border-color: #00A8B5;
    }

    .row-event {
        font-weight: 700;
        color: #F8FAFC;
        font-size: 0.95rem;
    }

    .row-sub {
        font-size: 0.75rem;
        color: #64748B;
        margin-top: 2px;
    }

    .row-matchup {
        color: #F59E0B;
        font-weight: 700;
        font-size: 0.9rem;
    }

    .row-time {
        color: #00E5F5;
        font-weight: 600;
        font-size: 0.85rem;
        text-align: right;
    }

    @media (max-width: 768px) {
        .board-row {
            grid-template-columns: 1fr;
            gap: 6px;
        }
        .row-time {
            text-align: left;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------
# 3. BUILD TICKER TEXT (duplicated once for seamless loop)
# ---------------------------------------------------------
ticker_segments = []
for ev in events:
    ticker_segments.append(
        f'<span class="ticker-item">'
        f'<span class="ticker-badge">{ev["short_name"]}</span>'
        f'{ev["main_event"]} &bull; {ev["date"]} @ {ev["main_card_time"]}'
        f'<span class="ticker-sep">//</span>'
        f'</span>'
    )
ticker_html = "".join(ticker_segments) * 2

mode_label = "LIVE FEED ACTIVE" if is_live else "DEMO BOARD // CONNECT API FOR LIVE DATA"

# ---------------------------------------------------------
# 4. RENDER BOARD
# ---------------------------------------------------------
st.markdown(
    f"""
    <div class="led-wrapper">
        <div class="ticker-container">
            <div class="ticker-track">
                {ticker_html}
            </div>
        </div>

        <div class="led-hero">
            <div class="led-topbar">
                <div class="led-status">
                    <span class="led-dot"></span>
                    <span>{next_event["status"]} // NEXT EVENT</span>
                </div>
                <div>{mode_label}</div>
            </div>
            <div class="led-event-title">{next_event["event"]}</div>
            <div class="led-matchup">{next_event["main_event"]}</div>
            <div class="led-meta-grid">
                <div class="led-meta-cell">
                    <div class="led-label">DATE</div>
                    <div class="led-value">{next_event["date"]}</div>
                </div>
                <div class="led-meta-cell">
                    <div class="led-label">MAIN CARD</div>
                    <div class="led-value">{next_event["main_card_time"]}</div>
                </div>
                <div class="led-meta-cell">
                    <div class="led-label">PRELIMS</div>
                    <div class="led-value">{next_event.get("prelim_time", "TBA")}</div>
                </div>
                <div class="led-meta-cell">
                    <div class="led-label">BOUT FORMAT</div>
                    <div class="led-value">{next_event.get("weight_class", "MAIN")} // {next_event.get("rounds", "5 RDS")}</div>
                </div>
            </div>
        </div>

        <div class="board-header">UPCOMING FIGHT SCHEDULE</div>
    """,
    unsafe_allow_html=True,
)

for ev in events:
    st.markdown(
        f"""
        <div class="led-wrapper">
            <div class="board-row">
                <div>
                    <div class="row-event">{ev["short_name"]}</div>
                    <div class="row-sub">{ev["status"]}</div>
                </div>
                <div>
                    <div class="row-matchup">{ev["main_event"]}</div>
                    <div class="row-sub">CO-MAIN: {ev.get("co_main", "TBA")}</div>
                </div>
                <div>
                    <div class="row-sub">{ev["date"]}</div>
                    <div class="row-sub">{ev.get("location", "TBA")}</div>
                </div>
                <div class="row-time">{ev["main_card_time"]}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("</div>", unsafe_allow_html=True)

if not is_live:
    st.caption("Showing sample LED schedule. Once you add your API key in Streamlit Secrets, we can swap in live UFC JSON automatically.")
