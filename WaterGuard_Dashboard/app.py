"""Application ASGI chargée par Vercel et par la CLI Streamlit."""

import os
from pathlib import Path

import streamlit as st

from waterguard.exports import routes

# Les messages restent sur le WebSocket, y compris après le reroutage HTTP.
os.environ.setdefault("STREAMLIT_GLOBAL_MIN_CACHED_MESSAGE_SIZE", "2147483647")

app = st.App(Path(__file__).with_name("streamlit_app.py"), routes=routes)

if __name__ == "__main__":
    app.run()
