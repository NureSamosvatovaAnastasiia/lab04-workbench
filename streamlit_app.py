import os

import streamlit as st
from dotenv import load_dotenv

load_dotenv()
st.set_page_config(page_title="Робоче місце SRE", layout="wide")


@st.cache_resource
def build_service():
    from google import genai
    from google.adk.models import Gemini
    from google.genai import types

    from kb import config
    from kb.tools import build_tools
    from workbench.journal import Journal
    from workbench.service import Service

    tools = build_tools()
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    client = genai.Client()

    def search(query):
        hits = tools.store.search(query, tools.top_k)
        return [h for h in hits if h["distance"] <= tools.max_distance]

    return Service(
        Gemini(model=model, retry_options=types.HttpRetryOptions(attempts=3)), search,
        lambda prompt: client.models.generate_content(model=model, contents=prompt).text,
        Journal(os.getenv("WORKBENCH_DB_PATH", "workbench.db")), config.vault_path())


missing = [v for v in ("GEMINI_API_KEY", "OBSIDIAN_VAULT") if not os.getenv(v)]
if missing:
    st.error("Відсутня конфігурація: " + ", ".join(missing) + ". Заповніть файл .env")
    st.stop()

from workbench.ui import render

render(build_service())
