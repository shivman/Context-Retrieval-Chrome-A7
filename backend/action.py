from .model_router import build_client, get_provider_config


def generate_rag_answer(query: str, results: list[dict]) -> str | None:
    cfg = get_provider_config(task="rag_answer")
    if not cfg or not results:
        return None

    context_lines = []
    for i, item in enumerate(results[:5], start=1):
        context_lines.append(
            f"[{i}] title={item.get('title', '')}\n"
            f"url={item.get('url', '')}\n"
            f"snippet={item.get('snippet', '')}"
        )
    context = "\n\n".join(context_lines)
    prompt = (
        "You are a helpful memory assistant. Use only the retrieved context.\n"
        "If context is insufficient, say so briefly.\n"
        "Respond in concise bullet points.\n\n"
        f"User query: {query}\n\n"
        f"Retrieved context:\n{context}"
    )

    try:
        client = build_client(cfg)
        resp = client.chat.completions.create(
            model=cfg.model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=350,
        )
        return (resp.choices[0].message.content or "").strip()
    except Exception:
        return None
