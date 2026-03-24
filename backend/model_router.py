import os
from dataclasses import dataclass

from openai import OpenAI


@dataclass
class ProviderConfig:
    provider: str
    base_url: str
    api_key: str
    model: str


def resolve_longcat_model(role: str | None = None) -> str:
    selected = (role or os.environ.get("LONGCAT_DEFAULT_ROLE", "chat")).strip().lower()
    mapping = {
        "chat": os.environ.get("LONGCAT_MODEL_CHAT", "LongCat-Flash-Chat"),
        "thinking": os.environ.get("LONGCAT_MODEL_THINKING", "LongCat-Flash-Thinking-2601"),
        "lite": os.environ.get("LONGCAT_MODEL_LITE", "LongCat-Flash-Lite"),
        "omni": os.environ.get("LONGCAT_MODEL_OMNI", "LongCat-Flash-Omni-2603"),
    }
    return mapping.get(selected, mapping["chat"])


def get_provider_config(task: str = "rag_answer") -> ProviderConfig | None:
    """
    Provider routing for multi-model architecture.
    Keeps current behavior defaulting to Cerebras for assignment7 RAG answers,
    while enabling LongCat via env toggle for future assignments.
    """
    task = (task or "").strip().lower()
    prefer_longcat = os.environ.get("RAG_PROVIDER", "cerebras").strip().lower() == "longcat"

    if task == "rag_answer" and prefer_longcat:
        key = os.environ.get("LONGCAT_API_KEY", "").strip()
        if key:
            role = os.environ.get("LONGCAT_DEFAULT_ROLE", "chat")
            return ProviderConfig(
                provider="longcat",
                base_url=os.environ.get("LONGCAT_BASE_URL", "https://api.longcat.chat/openai"),
                api_key=key,
                model=resolve_longcat_model(role),
            )

    key = os.environ.get("CEREBRAS_API_KEY", "").strip()
    if key:
        return ProviderConfig(
            provider="cerebras",
            base_url="https://api.cerebras.ai/v1",
            api_key=key,
            model="llama3.1-8b",
        )
    return None


def build_client(cfg: ProviderConfig) -> OpenAI:
    return OpenAI(base_url=cfg.base_url, api_key=cfg.api_key)
