from dataclasses import dataclass


@dataclass
class DecisionOutput:
    next_action_node: str


def decide_for_index() -> DecisionOutput:
    return DecisionOutput(next_action_node="index_page")


def decide_for_search(query: str) -> DecisionOutput:
    if not query:
        return DecisionOutput(next_action_node="no_query")
    return DecisionOutput(next_action_node="search_memory")
