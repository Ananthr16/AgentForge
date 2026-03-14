"""Generate deterministic summaries for chunks."""


def summarize_chunk(chunk: dict) -> str:
    """Generate a lightweight summary for a chunk."""
    ctype = chunk.get("type") or ""
    symbol = chunk.get("symbol") or ""
    file = chunk.get("file") or ""
    linked = chunk.get("linked_entities") or {}

    if ctype == "route_handler":
        method = linked.get("method") or ""
        route = linked.get("route") or ""
        return f"{method} {route} route handler for {symbol}".strip() or f"Route handler {symbol} in {file}"

    if ctype == "schema_definition":
        return f"Pydantic schema {symbol}" if symbol else f"Schema in {file}"

    if ctype == "service_function":
        return f"Service function {symbol} in {file}" if symbol else f"Service in {file}"

    if ctype == "model_definition":
        return f"Model definition {symbol}" if symbol else f"Model in {file}"

    if ctype == "auth_dependency":
        return f"Auth dependency in {file}" if file else "Auth dependency"

    if ctype == "database_setup":
        return f"Database setup in {file}" if file else "Database setup"

    if ctype == "utility_function":
        return f"Utility function {symbol} in {file}" if symbol else f"Utility in {file}"

    if ctype == "file_summary":
        return f"File summary for {file}" if file else "File summary"

    return f"{ctype} {symbol} in {file}".strip() or "Chunk"


def apply_summaries(chunks: list[dict]) -> list[dict]:
    """Apply summaries to all chunks in place. Returns chunks."""
    for c in chunks:
        c["summary"] = summarize_chunk(c)
    return chunks
