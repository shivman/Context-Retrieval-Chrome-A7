from pydantic import BaseModel, Field
from typing import List, Optional


class PageIngestRequest(BaseModel):
    url: str
    title: str = ""
    content: str


class SearchRequest(BaseModel):
    query: str
    top_k: int = Field(default=5, ge=1, le=20)


class SearchResult(BaseModel):
    url: str
    title: str
    snippet: str
    score: float


class SearchResponse(BaseModel):
    results: List[SearchResult]
    answer: Optional[str] = None
    embedding_provider: str = "unknown"
