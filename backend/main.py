from pathlib import Path
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from .agent import AgentOrchestrator
from .memory import MemoryModule
from .memory_store import MemoryStore
from .models import PageIngestRequest, SearchRequest, SearchResponse

dotenv_path = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(dotenv_path)

app = FastAPI(title="Assignment 7 Memory Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

store = MemoryStore(Path(__file__).resolve().parent / "data")
memory_module = MemoryModule(store)


def _config_status() -> dict:
    openrouter_ok = bool(os.environ.get("OPENROUTER_API_KEY"))
    cerebras_ok = bool(os.environ.get("CEREBRAS_API_KEY"))
    longcat_ok = bool(os.environ.get("LONGCAT_API_KEY"))
    rag_provider = os.environ.get("RAG_PROVIDER", "cerebras").strip().lower()
    warnings = []
    if not openrouter_ok:
        warnings.append("OPENROUTER_API_KEY is missing: embeddings may fall back to hash mode.")
    if rag_provider == "longcat" and not longcat_ok:
        warnings.append("RAG_PROVIDER=longcat but LONGCAT_API_KEY is missing.")
    if rag_provider != "longcat" and not cerebras_ok:
        warnings.append("CEREBRAS_API_KEY is missing: answer generation is disabled.")
    return {
        "openrouter_configured": openrouter_ok,
        "cerebras_configured": cerebras_ok,
        "longcat_configured": longcat_ok,
        "rag_provider": rag_provider,
        "warnings": warnings,
    }


agent = AgentOrchestrator(memory_module=memory_module, config_status_fn=_config_status)


@app.get("/health")
def health():
    cfg = _config_status()
    return {
        "status": "ok",
        "indexed_chunks": memory_module.indexed_chunks,
        "embedding_provider": memory_module.embedding_provider,
        "config": cfg,
    }


@app.get("/config-status")
def config_status():
    return _config_status()


@app.post("/api/index")
def index_page(req: PageIngestRequest):
    added = agent.index_page(req.url, req.title, req.content)
    return {"status": "indexed", "chunks_added": added, "url": req.url}


@app.post("/api/search", response_model=SearchResponse)
def search(req: SearchRequest):
    agent_result = agent.search_memory(req.query, req.top_k)
    return SearchResponse(
        results=agent_result.results,
        answer=agent_result.answer,
        embedding_provider=agent_result.embedding_provider,
    )
