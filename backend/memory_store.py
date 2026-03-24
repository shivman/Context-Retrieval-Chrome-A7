import hashlib
import json
import os
import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List

import faiss
import numpy as np
from openai import OpenAI


EMBED_DIM = 384


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[a-zA-Z0-9_]+", text.lower())


def _hash_embed(text: str, dim: int = EMBED_DIM) -> np.ndarray:
    """
    Lightweight local embedding fallback using token hashing.
    This keeps the MVP self-contained; can be swapped to nomic embeddings later.
    """
    vec = np.zeros(dim, dtype=np.float32)
    tokens = _tokenize(text)
    if not tokens:
        return vec
    for token in tokens:
        h = int(hashlib.sha256(token.encode("utf-8")).hexdigest(), 16)
        idx = h % dim
        sign = -1.0 if ((h >> 8) & 1) else 1.0
        vec[idx] += sign
    norm = np.linalg.norm(vec)
    if norm > 0:
        vec = vec / norm
    return vec


@dataclass
class ChunkMeta:
    url: str
    title: str
    snippet: str


class MemoryStore:
    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.index_path = self.data_dir / "index.faiss"
        self.meta_path = self.data_dir / "metadata.json"

        self.dim = EMBED_DIM
        self.embedding_provider = "hash"
        self.openrouter_model = "text-embedding-3-small"
        self._openrouter_client = None
        self.index = faiss.IndexFlatIP(self.dim)
        self.metadata: List[ChunkMeta] = []
        self._load()
        self._configure_provider()

    def _configure_provider(self) -> None:
        api_key = os.environ.get("OPENROUTER_API_KEY")
        if not api_key:
            self.embedding_provider = "hash"
            return
        try:
            self._openrouter_client = OpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=api_key,
            )
            probe = self._embed_with_openrouter("hello world")
            if probe is not None and probe.size > 0:
                self.dim = int(probe.shape[0])
                self.embedding_provider = "openrouter"
                if self.index.d != self.dim:
                    self._rebuild_from_metadata()
                return
        except Exception:
            pass

        self.embedding_provider = "hash"
        self.dim = EMBED_DIM
        if self.index.d != self.dim:
            self._rebuild_from_metadata()

    def _embed_with_openrouter(self, text: str) -> np.ndarray | None:
        if not self._openrouter_client:
            return None
        resp = self._openrouter_client.embeddings.create(
            model=self.openrouter_model,
            input=text,
        )
        emb = np.array(resp.data[0].embedding, dtype=np.float32)
        norm = np.linalg.norm(emb)
        if norm > 0:
            emb = emb / norm
        return emb

    def _embed(self, text: str) -> np.ndarray:
        if self.embedding_provider == "openrouter":
            try:
                emb = self._embed_with_openrouter(text)
                if emb is not None:
                    return emb
            except Exception:
                # Temporary provider failures should not break indexing/search.
                pass
        return _hash_embed(text, self.dim)

    def _load(self) -> None:
        if self.index_path.exists():
            self.index = faiss.read_index(str(self.index_path))
            self.dim = self.index.d
        if self.meta_path.exists():
            raw = json.loads(self.meta_path.read_text(encoding="utf-8"))
            self.metadata = [ChunkMeta(**m) for m in raw]

    def _persist(self) -> None:
        faiss.write_index(self.index, str(self.index_path))
        self.meta_path.write_text(
            json.dumps([asdict(m) for m in self.metadata], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _rebuild_from_metadata(self) -> None:
        self.index = faiss.IndexFlatIP(self.dim)
        if not self.metadata:
            return
        vectors = np.stack([self._embed(m.snippet) for m in self.metadata]).astype(np.float32)
        self.index.add(vectors)

    def _chunks(self, text: str, chunk_size: int = 900, overlap: int = 150) -> List[str]:
        text = re.sub(r"\s+", " ", text).strip()
        if not text:
            return []
        chunks: List[str] = []
        i = 0
        n = len(text)
        while i < n:
            chunk = text[i : i + chunk_size]
            chunks.append(chunk)
            if i + chunk_size >= n:
                break
            i += max(1, chunk_size - overlap)
        return chunks

    def add_page(self, url: str, title: str, content: str) -> int:
        page_chunks = self._chunks(content)
        if not page_chunks:
            return 0

        # Remove existing chunks for same URL to avoid duplicates on re-index.
        self._remove_url(url)

        vectors = np.stack([self._embed(c) for c in page_chunks]).astype(np.float32)
        self.index.add(vectors)
        self.metadata.extend(
            ChunkMeta(url=url, title=title or url, snippet=c[:260]) for c in page_chunks
        )
        self._persist()
        return len(page_chunks)

    def _remove_url(self, url: str) -> None:
        if not self.metadata:
            return
        keep_indices = [i for i, m in enumerate(self.metadata) if m.url != url]
        if len(keep_indices) == len(self.metadata):
            return
        if not keep_indices:
            self.index = faiss.IndexFlatIP(self.dim)
            self.metadata = []
            return
        kept_meta = [self.metadata[i] for i in keep_indices]
        rebuilt = faiss.IndexFlatIP(self.dim)
        vectors = np.stack([self._embed(m.snippet) for m in kept_meta]).astype(np.float32)
        rebuilt.add(vectors)
        self.index = rebuilt
        self.metadata = kept_meta

    def search(self, query: str, top_k: int = 5):
        if not self.metadata or self.index.ntotal == 0:
            return []
        q = self._embed(query).reshape(1, -1).astype(np.float32)
        scores, ids = self.index.search(q, min(top_k * 3, self.index.ntotal))
        out = []
        seen_urls = set()
        for score, idx in zip(scores[0], ids[0]):
            if idx < 0 or idx >= len(self.metadata):
                continue
            meta = self.metadata[idx]
            if meta.url in seen_urls:
                continue
            seen_urls.add(meta.url)
            out.append(
                {
                    "url": meta.url,
                    "title": meta.title,
                    "snippet": meta.snippet,
                    "score": float(score),
                }
            )
            if len(out) >= top_k:
                break
        return out
