"""Build LLM prompt from retrieved chunks + system prompt."""


from pipeline.retriever import ScoredChunk

CONTEXT_TEMPLATE = """Context:
{context}

Question: {query}"""


def assemble_prompt(
    query: str,
    chunks: list[ScoredChunk],
    system_prompt: str = "You are a helpful assistant.",
    max_context_tokens: int = 4096,
) -> list[dict]:
    """Returns OpenAI-format messages: [system, user(context+query)]."""
    # Build context from chunks, respecting token budget
    context_parts: list[str] = []
    token_count = 0
    for chunk in chunks:
        chunk_tokens = len(chunk.text.split())
        if token_count + chunk_tokens > max_context_tokens:
            break
        source_label = f"[Source: {chunk.source}]" if chunk.source else ""
        context_parts.append(f"{source_label}\n{chunk.text}")
        token_count += chunk_tokens

    context = "\n\n---\n\n".join(context_parts) if context_parts else "No relevant context found."

    user_message = CONTEXT_TEMPLATE.format(context=context, query=query)

    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_message},
    ]
