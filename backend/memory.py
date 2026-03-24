from .memory_store import MemoryStore


class MemoryModule:
    def __init__(self, store: MemoryStore):
        self.store = store

    def save_page(self, url: str, title: str, content: str) -> int:
        return self.store.add_page(url=url, title=title, content=content)

    def retrieve(self, query: str, top_k: int):
        return self.store.search(query=query, top_k=top_k)

    @property
    def embedding_provider(self) -> str:
        return self.store.embedding_provider

    @property
    def indexed_chunks(self) -> int:
        return self.store.index.ntotal
