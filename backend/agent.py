from dataclasses import dataclass

from .action import generate_rag_answer
from .decision import decide_for_index, decide_for_search
from .memory import MemoryModule
from .perception import perceive_for_index, perceive_for_search


@dataclass
class AgentSearchOutput:
    results: list[dict]
    answer: str | None
    embedding_provider: str


class AgentOrchestrator:
    def __init__(self, memory_module: MemoryModule, config_status_fn):
        self.memory = memory_module
        self.config_status_fn = config_status_fn

    def index_page(self, url: str, title: str, content: str) -> int:
        perception = perceive_for_index(url=url, title=title, content=content)
        decision = decide_for_index()
        if decision.next_action_node != "index_page":
            return 0
        return self.memory.save_page(
            url=perception.url,
            title=perception.title,
            content=perception.content,
        )

    def search_memory(self, query: str, top_k: int) -> AgentSearchOutput:
        perception = perceive_for_search(query=query)
        decision = decide_for_search(perception.query)
        if decision.next_action_node == "no_query":
            return AgentSearchOutput(
                results=[],
                answer="Please provide a non-empty query.",
                embedding_provider=self.memory.embedding_provider,
            )

        results = self.memory.retrieve(query=perception.query, top_k=top_k)
        answer = generate_rag_answer(perception.query, results)
        cfg = self.config_status_fn()
        if results and not answer and not cfg["cerebras_configured"]:
            answer = "Cerebras API key missing. Add CEREBRAS_API_KEY in .env to enable generated answers."
        return AgentSearchOutput(
            results=results,
            answer=answer,
            embedding_provider=self.memory.embedding_provider,
        )
