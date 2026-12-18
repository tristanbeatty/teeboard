import streamlit as st

st.title("Home")

col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Next UFC Event", "UFC Fight Night", "Sat, 7:00 PM CST")
with col2:
    st.metric("Tracked Items", "3")
with col3:
    st.metric("Data Last Updated", "Today")

st.divider()
st.subheader("Quick Links")
st.page_link("app_pages/ufc.py", label="Open UFC Schedule", icon=":material/sports_mma:")
st.page_link("app_pages/tools.py", label="Open Utilities", icon=":material/build:")
