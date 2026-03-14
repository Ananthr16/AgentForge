"""Chunk repository source files into retrievable units."""

import logging
import re
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)

CHUNK_TYPES = (
    "route_handler",
    "schema_definition",
    "service_function",
    "model_definition",
    "auth_dependency",
    "database_setup",
    "utility_function",
    "file_summary",
)


def _read_file(source_root: Path, rel_file: str) -> Optional[str]:
    """Read file content. rel_file is e.g. main.py or routers/users.py."""
    path = source_root / rel_file
    if not path.exists():
        return None
    try:
        return path.read_text(encoding="utf-8")
    except OSError as e:
        logger.warning("Could not read %s: %s", path, e)
        return None


def _extract_def_block(content: str, symbol: str) -> Optional[str]:
    """Extract function or method body by name. Uses regex."""
    # Match def symbol(...) and capture until next def/class at column 0
    pattern = rf"^def\s+{re.escape(symbol)}\s*\([^)]*\)[^:]*:(.*?)(?=^def\s|\Z)"
    m = re.search(pattern, content, re.MULTILINE | re.DOTALL)
    if m:
        return m.group(0).strip()
    return None


def _extract_class_block(content: str, symbol: str) -> Optional[str]:
    """Extract class body by name."""
    pattern = rf"^class\s+{re.escape(symbol)}\s*\([^)]*\)[^:]*:(.*?)(?=^class\s|^def\s|\Z)"
    m = re.search(pattern, content, re.MULTILINE | re.DOTALL)
    if m:
        return m.group(0).strip()
    return None


def _extract_first_def_or_class(content: str) -> Optional[tuple[str, str]]:
    """Extract first top-level def or class. Returns (kind, symbol)."""
    m = re.search(r"^def\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\(", content, re.MULTILINE)
    if m:
        return ("def", m.group(1))
    m = re.search(r"^class\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*[:(]", content, re.MULTILINE)
    if m:
        return ("class", m.group(1))
    return None


def _make_chunk(
    chunk_id: str,
    file: str,
    chunk_type: str,
    symbol: Optional[str],
    text: str,
    linked_entities: dict[str, Any],
    tags: list[str],
) -> dict:
    """Build chunk dict."""
    return {
        "chunk_id": chunk_id,
        "file": file,
        "type": chunk_type,
        "symbol": symbol or "",
        "summary": "",  # Filled by chunk_summary
        "text": text,
        "tags": tags,
        "linked_entities": linked_entities,
    }


def _chunk_route_handlers(
    source_root: Path,
    routes: list[dict],
    chunk_counter: list[int],
) -> list[dict]:
    """Chunk route handlers from route_inventory."""
    chunks = []
    seen = set()
    for r in routes:
        file = r.get("file") or ""
        handler = r.get("handler") or ""
        path = r.get("path") or ""
        method = r.get("method") or ""
        if not file or not handler:
            continue
        key = (file, handler)
        if key in seen:
            continue
        seen.add(key)
        content = _read_file(source_root, file)
        if not content:
            continue
        block = _extract_def_block(content, handler)
        if not block:
            block = content[:2000]  # Fallback: first 2k chars
        chunk_counter[0] += 1
        cid = f"chunk_{chunk_counter[0]:03d}"
        chunks.append(
            _make_chunk(
                cid,
                file,
                "route_handler",
                handler,
                block,
                {"route": path, "method": method, "handler": handler},
                tags=[path.strip("/") or "root", method.lower(), "route"],
            )
        )
    return chunks


def _chunk_schemas(
    source_root: Path,
    schemas: list[dict],
    chunk_counter: list[int],
) -> list[dict]:
    """Chunk schema definitions from schema_inventory."""
    chunks = []
    seen = set()
    for s in schemas:
        file = s.get("file") or ""
        name = s.get("name") or s.get("class") or ""
        if not file or not name or name == "unknown":
            continue
        key = (file, name)
        if key in seen:
            continue
        seen.add(key)
        content = _read_file(source_root, file)
        if not content:
            continue
        block = _extract_class_block(content, name)
        if not block:
            block = content[:2000]
        chunk_counter[0] += 1
        cid = f"chunk_{chunk_counter[0]:03d}"
        chunks.append(
            _make_chunk(
                cid,
                file,
                "schema_definition",
                name,
                block,
                {"schema": name},
                tags=["schema", name.lower()],
            )
        )
    return chunks


def _chunk_services(
    source_root: Path,
    services: list[dict],
    chunk_counter: list[int],
) -> list[dict]:
    """Chunk service functions from service_inventory."""
    chunks = []
    seen = set()
    for s in services:
        file = s.get("file") or ""
        functions = s.get("functions") or []
        name = s.get("name") or s.get("function")
        if functions:
            for fn in functions:
                key = (file, fn)
                if key in seen:
                    continue
                seen.add(key)
                content = _read_file(source_root, file)
                if not content:
                    continue
                block = _extract_def_block(content, fn)
                if not block:
                    block = content[:2000]
                chunk_counter[0] += 1
                cid = f"chunk_{chunk_counter[0]:03d}"
                chunks.append(
                    _make_chunk(
                        cid,
                        file,
                        "service_function",
                        fn,
                        block,
                        {"service": fn},
                        tags=["service", fn.lower()],
                    )
                )
        elif name and file:
            key = (file, name)
            if key in seen:
                continue
            seen.add(key)
            content = _read_file(source_root, file)
            if not content:
                continue
            block = _extract_def_block(content, name)
            if not block:
                block = content[:2000]
            chunk_counter[0] += 1
            cid = f"chunk_{chunk_counter[0]:03d}"
            chunks.append(
                _make_chunk(
                    cid,
                    file,
                    "service_function",
                    name,
                    block,
                    {"service": name},
                    tags=["service", name.lower()],
                )
            )
    return chunks


def _chunk_models(
    source_root: Path,
    models: list[dict],
    chunk_counter: list[int],
) -> list[dict]:
    """Chunk model definitions from model_inventory."""
    chunks = []
    seen = set()
    for m in models:
        file = m.get("file") or ""
        name = m.get("name") or m.get("class") or ""
        if not file or not name:
            continue
        key = (file, name)
        if key in seen:
            continue
        seen.add(key)
        content = _read_file(source_root, file)
        if not content:
            continue
        block = _extract_class_block(content, name)
        if not block:
            block = content[:2000]
        chunk_counter[0] += 1
        cid = f"chunk_{chunk_counter[0]:03d}"
        chunks.append(
            _make_chunk(
                cid,
                file,
                "model_definition",
                name,
                block,
                {"model": name},
                tags=["model", name.lower()],
            )
        )
    return chunks


def _chunk_auth_files(
    source_root: Path,
    files: list[str],
    chunk_counter: list[int],
) -> list[dict]:
    """Chunk auth-related files from auth_summary."""
    chunks = []
    for f in files:
        if not f:
            continue
        content = _read_file(source_root, f)
        if not content:
            continue
        first = _extract_first_def_or_class(content)
        if first:
            kind, sym = first
            block = (
                _extract_def_block(content, sym)
                if kind == "def"
                else _extract_class_block(content, sym)
            )
            text = block or content[:2000]
        else:
            text = content[:2000]
        chunk_counter[0] += 1
        cid = f"chunk_{chunk_counter[0]:03d}"
        chunks.append(
            _make_chunk(
                cid,
                f,
                "auth_dependency",
                first[1] if first else None,
                text,
                {"auth_file": f},
                tags=["auth", "dependency"],
            )
        )
    return chunks


def _chunk_database_files(
    source_root: Path,
    files: list[str],
    chunk_counter: list[int],
) -> list[dict]:
    """Chunk database setup files from database_summary."""
    chunks = []
    for f in files:
        if not f:
            continue
        content = _read_file(source_root, f)
        if not content:
            continue
        first = _extract_first_def_or_class(content)
        if first:
            kind, sym = first
            block = (
                _extract_def_block(content, sym)
                if kind == "def"
                else _extract_class_block(content, sym)
            )
            text = block or content[:2000]
        else:
            text = content[:2000]
        chunk_counter[0] += 1
        cid = f"chunk_{chunk_counter[0]:03d}"
        chunks.append(
            _make_chunk(
                cid,
                f,
                "database_setup",
                first[1] if first else None,
                text,
                {"db_file": f},
                tags=["database", "setup"],
            )
        )
    return chunks


def _chunk_file_summaries(
    source_root: Path,
    python_files: list[str],
    chunk_counter: list[int],
) -> list[dict]:
    """Create lightweight file_summary chunks."""
    chunks = []
    for f in python_files:
        if not f:
            continue
        content = _read_file(source_root, f)
        if not content:
            continue
        lines = content.splitlines()
        preview = "\n".join(lines[:30]) if len(lines) > 30 else content
        chunk_counter[0] += 1
        cid = f"chunk_{chunk_counter[0]:03d}"
        chunks.append(
            _make_chunk(
                cid,
                f,
                "file_summary",
                None,
                preview[:1500],
                {"file": f},
                tags=["file", "summary", f.replace(".py", "")],
            )
        )
    return chunks


def build_chunks(global_context: dict, source_root: Path) -> list[dict]:
    """
    Build all chunks from global_context and repo source.
    Returns list of chunk dicts. Order is deterministic for stable chunk IDs.
    """
    counter: list[int] = [0]
    all_chunks: list[dict] = []

    route_inv = global_context.get("route_inventory") or {}
    routes = sorted(
        route_inv.get("routes") or [],
        key=lambda r: (r.get("file") or "", r.get("handler") or ""),
    )
    all_chunks.extend(_chunk_route_handlers(source_root, routes, counter))

    schema_inv = global_context.get("schema_inventory") or {}
    schemas = sorted(
        schema_inv.get("schemas") or [],
        key=lambda s: (s.get("file") or "", s.get("name") or s.get("class") or ""),
    )
    all_chunks.extend(_chunk_schemas(source_root, schemas, counter))

    service_inv = global_context.get("service_inventory") or {}
    services = sorted(
        service_inv.get("services") or [],
        key=lambda s: (s.get("file") or "", str(s.get("functions") or s.get("name") or s.get("function") or "")),
    )
    all_chunks.extend(_chunk_services(source_root, services, counter))

    model_inv = global_context.get("model_inventory") or {}
    models = sorted(
        model_inv.get("models") or [],
        key=lambda m: (m.get("file") or "", m.get("name") or m.get("class") or ""),
    )
    all_chunks.extend(_chunk_models(source_root, models, counter))

    auth = global_context.get("auth_summary") or {}
    auth_files = sorted(auth.get("files") or [])
    all_chunks.extend(_chunk_auth_files(source_root, auth_files, counter))

    db = global_context.get("database_summary") or {}
    db_files = sorted(db.get("files") or [])
    all_chunks.extend(_chunk_database_files(source_root, db_files, counter))

    repo_struct = global_context.get("repo_structure") or {}
    python_files = sorted(repo_struct.get("python_files") or [])
    file_set = {c["file"] for c in all_chunks}
    remaining = sorted(f for f in python_files if f not in file_set)
    all_chunks.extend(_chunk_file_summaries(source_root, remaining, counter))

    return all_chunks
