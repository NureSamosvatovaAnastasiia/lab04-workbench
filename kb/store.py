import chromadb

from . import config


class EmbedderMismatch(RuntimeError):
    pass


def make_client(path: str | None = None):
    if config.CHROMA_HOST and path is None:
        return chromadb.HttpClient(host=config.CHROMA_HOST, port=8000)
    return chromadb.PersistentClient(path=path or config.CHROMA_PATH)


class KnowledgeStore:
    def __init__(self, embedder, name: str, client=None, rebuild: bool = False) -> None:
        self.embedder = embedder
        client = client or make_client()
        if rebuild and name in [c.name for c in client.list_collections()]:
            client.delete_collection(name)
        self.collection = client.get_or_create_collection(
            name, embedding_function=None,
            configuration={"hnsw": {"space": "cosine"}},
            metadata={"embedder": embedder.name})
        built = (self.collection.metadata or {}).get("embedder")
        if built != embedder.name:
            raise EmbedderMismatch(f"колекцію побудовано {built}, зараз {embedder.name}; запустіть --rebuild")

    def hashes(self) -> dict[str, str]:
        metas = self.collection.get(include=["metadatas"])["metadatas"]
        return {m["path"]: m["note_hash"] for m in metas}

    def delete_note(self, path: str) -> None:
        self.collection.delete(where={"path": path})

    def replace_note(self, note, chunks) -> None:
        # спершу ембединги: якщо API впаде, старі фрагменти залишаться
        vectors = self.embedder.embed_documents([c.embed_text for c in chunks])
        self.delete_note(note.path)
        metadatas = []
        for chunk in chunks:
            meta = {"path": note.path, "title": note.title, "heading": chunk.heading,
                    "note_hash": note.digest, "source": note.source, "updated": note.updated}
            if note.tags:
                meta["tags"] = note.tags
            metadatas.append(meta)
        self.collection.upsert(ids=[c.id for c in chunks], embeddings=vectors,
                               documents=[c.text for c in chunks], metadatas=metadatas)

    def search(self, query: str, k: int = 4, tag: str | None = None) -> list[dict]:
        count = self.collection.count()
        if not count:
            return []
        found = self.collection.query(
            query_embeddings=[self.embedder.embed_query(query)], n_results=min(k, count),
            where={"tags": {"$contains": tag}} if tag else None)
        return [{"text": text, "distance": dist, **meta} for text, meta, dist in
                zip(found["documents"][0], found["metadatas"][0], found["distances"][0])]
