"""Semantic-style retrieval fallback using text scoring (no embeddings)."""

from .common import tokenize


def score_chunk(chunk: dict, query_tokens: list[str]) -> float:
    """
    Score chunk by token overlap with query.
    Returns float in [0, 1].
    """
    if not query_tokens:
        return 0.0

    summary = (chunk.get("summary") or "").lower()
    text = (chunk.get("text") or "").lower()
    file = (chunk.get("file") or "").lower()
    symbol = (chunk.get("symbol") or "").lower()
    tags = [t.lower() for t in (chunk.get("tags") or [])]

    summary_tokens = set(tokenize(summary))
    text_tokens = set(tokenize(text))
    all_tokens = summary_tokens | text_tokens | {file.replace(".py", "")} | {symbol} | set(tags)

    qset = set(query_tokens)
    overlap = len(qset & all_tokens) / max(len(qset), 1)
    if overlap == 0:
        return 0.0

    # Boost for summary match
    summary_overlap = len(qset & summary_tokens) / max(len(qset), 1)
    score = 0.4 * overlap + 0.6 * (0.5 * overlap + 0.5 * min(summary_overlap * 1.5, 1.0))
    return min(score, 1.0)


def retrieve_semantic_fallback(
    chunks: list[dict],
    chunk_summaries: dict[str, str],
    query_tokens: list[str],
    exclude_ids: set[str],
    max_results: int,
) -> list[dict]:
    """
    Text-scored retrieval for chunks not in exclude_ids.
    Returns list of result dicts: chunk_id, file, type, symbol, score, source, summary.
    """
    scored: list[tuple[float, dict]] = []
    for c in chunks:
        cid = c.get("chunk_id", "")
        if cid in exclude_ids:
            continue
        s = score_chunk(c, query_tokens)
        if s <= 0:
            continue
        summary = chunk_summaries.get(cid, c.get("summary", ""))
        scored.append((s, {
            "chunk_id": cid,
            "file": c.get("file", ""),
            "type": c.get("type", ""),
            "symbol": c.get("symbol", ""),
            "score": round(s, 4),
            "source": "semantic_fallback",
            "summary": summary,
        }))

    scored.sort(key=lambda x: (-x[0], x[1]["chunk_id"]))
    return [r[1] for r in scored[:max_results]]
