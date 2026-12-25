import argparse
import time

from . import config
from .chunker import chunk_note
from .embedder import GeminiEmbedder
from .store import KnowledgeStore
from .vault import note_files, parse_note


def index_vault(vault, store, chunk_chars: int = 1200) -> dict:
    old = store.hashes()
    stats = dict(added=0, updated=0, unchanged=0, deleted=0, chunks=0)
    seen = set()
    for file in note_files(vault):
        note = parse_note(vault, file)
        chunks = chunk_note(note, chunk_chars)
        if not chunks:
            continue
        seen.add(note.path)
        if old.get(note.path) == note.digest:
            stats["unchanged"] += 1
            continue
        store.replace_note(note, chunks)
        stats["updated" if note.path in old else "added"] += 1
        stats["chunks"] += len(chunks)
    for path in old.keys() - seen:
        store.delete_note(path)
        stats["deleted"] += 1
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rebuild", action="store_true")
    args = parser.parse_args()
    started = time.perf_counter()
    vault = config.vault_path()
    embedder = GeminiEmbedder(config.EMBED_MODEL, config.EMBED_DIM)
    store = KnowledgeStore(embedder, config.COLLECTION, rebuild=args.rebuild)
    s = index_vault(vault, store, config.CHUNK_CHARS)
    print(f"vault: {vault}")
    print(f"index: added {s['added']}, updated {s['updated']}, unchanged {s['unchanged']}, "
          f"deleted {s['deleted']}, chunks written {s['chunks']}")
    print(f"collection '{config.COLLECTION}': {store.collection.count()} chunks, "
          f"embedding calls: {embedder.calls}, time: {time.perf_counter() - started:.1f} s")
