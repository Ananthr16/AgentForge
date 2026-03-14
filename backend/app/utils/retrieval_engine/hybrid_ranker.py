"""Merge and rank deterministic + semantic retrieval results."""


def merge_and_rank(
    deterministic_results: list[dict],
    semantic_results: list[dict],
    max_results: int,
) -> list[dict]:
    """
    Merge results: deterministic first, semantic fills remaining.
    Deduplicate by chunk_id. Sort deterministically.
    """
    seen: set[str] = set()
    merged: list[dict] = []

    for r in deterministic_results:
        cid = r.get("chunk_id", "")
        if cid and cid not in seen:
            seen.add(cid)
            merged.append(r)

    for r in semantic_results:
        cid = r.get("chunk_id", "")
        if cid and cid not in seen:
            seen.add(cid)
            merged.append(r)

    # Deterministic sort: by score desc, then chunk_id
    merged.sort(key=lambda x: (-x.get("score", 0), x.get("chunk_id", "")))
    return merged[:max_results]
