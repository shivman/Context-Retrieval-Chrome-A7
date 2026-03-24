from dataclasses import dataclass
import re


@dataclass
class PerceptionOutput:
    url: str
    title: str
    content: str
    query: str


def perceive_for_index(url: str, title: str, content: str) -> PerceptionOutput:
    clean_content = re.sub(r"\s+", " ", content or "").strip()
    clean_title = (title or "").strip()
    return PerceptionOutput(
        url=(url or "").strip(),
        title=clean_title,
        content=clean_content,
        query="",
    )


def perceive_for_search(query: str) -> PerceptionOutput:
    clean_query = re.sub(r"\s+", " ", query or "").strip()
    return PerceptionOutput(
        url="",
        title="",
        content="",
        query=clean_query,
    )
