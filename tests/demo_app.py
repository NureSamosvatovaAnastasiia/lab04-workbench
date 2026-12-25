import streamlit as st

from tests.demo import make_service
from workbench.ui import render

if "service" not in st.session_state:
    st.session_state.service = make_service()
st.info("Демонстраційний режим: підмінні моделі")
render(st.session_state.service)
