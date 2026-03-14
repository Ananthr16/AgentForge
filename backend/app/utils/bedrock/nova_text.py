"""Nova text model invocation via Bedrock."""

import json
import logging
from typing import Any, Dict, Optional

from ...config import config
from .client import get_bedrock_runtime_client

logger = logging.getLogger(__name__)


def _assemble_prompt(bundle: Dict[str, Any]) -> str:
    """Convert context bundle into a readable prompt for Nova."""
    parts = []
    b = bundle.get("bundle") or bundle

    role = b.get("role") or {}
    if role.get("text"):
        parts.append("## ROLE\n" + role["text"])

    constraints = b.get("global_constraints") or {}
    items = constraints.get("items") or []
    if items:
        parts.append("\n## GLOBAL CONSTRAINTS")
        for item in items:
            parts.append(f"- {item}")

    memory = b.get("memory_summary") or {}
    if memory:
        parts.append("\n## MEMORY SUMMARY")
        parts.append(json.dumps(memory, indent=2))


    iter_ctx = b.get("iteration_context")
    if iter_ctx:
        parts.append("\n## ITERATION CONTEXT")
        parts.append(json.dumps(iter_ctx, indent=2))

    retrieved = b.get("retrieved_context") or []
    if retrieved:
        parts.append("\n## RETRIEVED CONTEXT")
        for r in retrieved:
            parts.append(f"- [{r.get('file', '')}] {r.get('type', '')}: {r.get('summary', '')}")

    task = b.get("task") or {}
    if task.get("text"):
        parts.append("\n## TASK\n" + task["text"])

    output_fmt = b.get("output_format") or {}
    schema_hint = output_fmt.get("schema_hint") or {}
    parts.append("\n## OUTPUT FORMAT")
    parts.append("Return valid JSON only. Do not include markdown fences. Follow this schema:")
    parts.append(json.dumps(schema_hint, indent=2))

    return "\n".join(parts)


def invoke_nova_text(bundle: Dict[str, Any]) -> Optional[str]:
    """
    Invoke Nova text model with context bundle.
    Returns raw text output or None on failure.
    """
    prompt = _assemble_prompt(bundle)
    system = "You are a precise assistant. Return only valid JSON. No markdown or code fences."

    request_body = {
        "schemaVersion": "messages-v1",
        "messages": [{"role": "user", "content": [{"text": prompt}]}],
        "system": [{"text": system}],
        "inferenceConfig": {
            "maxTokens": 4096,
            "temperature": 0.3,
            "topP": 0.9,
        },
    }

    try:
        client = get_bedrock_runtime_client()
        response = client.invoke_model(
            modelId=config.NOVA_TEXT_MODEL_ID,
            contentType="application/json",
            accept="application/json",
            body=json.dumps(request_body),
        )
        return _extract_text_from_response(response)
    except Exception as e:
        logger.exception("Nova invocation failed: %s", e)
        return None


def _extract_text_from_response(response: Dict[str, Any]) -> Optional[str]:
    """Extract text from Bedrock invoke_model response."""
    body = response.get("body")
    if not body:
        return None
    raw = body.read()
    if not raw:
        return None
    try:
        data = json.loads(raw.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return raw.decode("utf-8", errors="replace")

    # Nova messages-v1 response: output.message.content[].text
    output = data.get("output") or data
    if isinstance(output, dict):
        msg = output.get("message") or output
        if isinstance(msg, dict):
            content = msg.get("content") or []
            for block in content:
                if isinstance(block, dict) and "text" in block:
                    return block["text"]
        if "content" in output:
            for block in output.get("content", []):
                if isinstance(block, dict) and "text" in block:
                    return block["text"]

    # Fallback: completion or text field
    if "completion" in data:
        return data["completion"]
    if "output" in data and isinstance(data["output"], str):
        return data["output"]
    return None
