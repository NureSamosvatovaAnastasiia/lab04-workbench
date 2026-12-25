# lab04-workbench: робоче місце SRE (варіант 12)
    uv sync
    cp .env.example .env        # ключ і абсолютний шлях до сховища
    uv run python -m kb.indexer
    uv run streamlit run streamlit_app.py
    uv run pytest
Демо (Linux/macOS): `PYTHONPATH=. uv run streamlit run tests/demo_app.py`
PowerShell: `$env:PYTHONPATH="."; uv run streamlit run tests/demo_app.py`
