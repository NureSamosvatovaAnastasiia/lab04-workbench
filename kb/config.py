import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def vault_path() -> Path:
    raw = os.getenv("OBSIDIAN_VAULT")
    if not raw:
        raise RuntimeError("Задайте OBSIDIAN_VAULT у .env")
    path = Path(raw).expanduser().resolve()
    if not path.is_dir():
        raise RuntimeError(f"Сховище не знайдено: {path}")
    return path


CHROMA_PATH = os.getenv("CHROMA_PATH", "./chroma_data")
CHROMA_HOST = os.getenv("CHROMA_HOST", "")
COLLECTION = os.getenv("KB_COLLECTION", "obsidian_kb")
EMBED_MODEL = os.getenv("EMBED_MODEL", "gemini-embedding-001")
EMBED_DIM = int(os.getenv("EMBED_DIM", "768"))
CHUNK_CHARS = int(os.getenv("KB_CHUNK_CHARS", "1200"))
TOP_K = int(os.getenv("KB_TOP_K", "4"))
MAX_DISTANCE = float(os.getenv("KB_MAX_DISTANCE", "0.45"))
