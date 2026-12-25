from . import config
from .embedder import GeminiEmbedder
from .store import KnowledgeStore
from .vault import parse_note, resolve_note_path

NOT_FOUND = "NOT_FOUND"


class KnowledgeTools:
    def __init__(self, vault, store, top_k: int = 4, max_distance: float = 0.45) -> None:
        self.vault, self.store = vault, store
        self.top_k, self.max_distance = top_k, max_distance

    def search_knowledge(self, query: str, tag: str = "") -> str:
        """Search the knowledge base of notes about code quality and refactoring.

        Args:
            query: what to look for.
            tag: optional tag filter: solid, smell, refactoring or analysis.
        """
        hits = self.store.search(query, self.top_k, tag or None)
        hits = [h for h in hits if h["distance"] <= self.max_distance]
        if not hits:
            return f"{NOT_FOUND}: no relevant notes for '{query}'."
        return "\n".join(
            f'<fragment source="[[{h["title"]}#{h["heading"].split(" > ")[-1]}]]" '
            f'path="{h["path"]}" distance="{h["distance"]:.3f}">\n{escape(h["text"])}\n</fragment>'
            for h in hits)

    def read_note(self, path: str) -> str:
        """Read one whole note by its path or title.

        Args:
            path: note path from a search result, or note title.
        """
        try:
            note = parse_note(self.vault.resolve(), resolve_note_path(self.vault, path))
        except ValueError as exc:
            return f"ERROR: {exc}"
        return f'<note source="[[{note.title}]]" path="{note.path}">\n{escape(note.body)}\n</note>'


def escape(text: str) -> str:
    for tag in ("fragment", "note"):
        text = text.replace(f"</{tag}", f"&lt;/{tag}").replace(f"<{tag}", f"&lt;{tag}")
    return text


_tools: KnowledgeTools | None = None


def build_tools() -> KnowledgeTools:
    global _tools
    if _tools is None:
        embedder = GeminiEmbedder(config.EMBED_MODEL, config.EMBED_DIM)
        _tools = KnowledgeTools(config.vault_path(), KnowledgeStore(embedder, config.COLLECTION),
                                config.TOP_K, config.MAX_DISTANCE)
    return _tools
