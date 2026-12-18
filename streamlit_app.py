import streamlit as st

st.set_page_config(
    page_title="Personal Hub",
    layout="wide",
)

pages = {
    "Overview": [
        st.Page("app_pages/home.py", title="Home", icon=":material/home:", default=True),
    ],
    "Trackers": [
        st.Page("app_pages/ufc.py", title="UFC Schedule", icon=":material/sports_mma:"),
    ],
    "Utilities": [
        st.Page("app_pages/tools.py", title="Tools", icon=":material/build:"),
    ],
}

pg = st.navigation(pages)
pg.run()
