import json
from typing import AsyncGenerator


async def format_sse_event(data: dict) -> str:
    """Format a dictionary as an SSE event string."""
    return f"data: {json.dumps(data)}\n\n"


def create_step_start_event(step: str, message: str) -> dict:
    return {"event": "step_start", "step": step, "message": message}


def create_token_event(step: str, content: str) -> dict:
    return {"event": "token", "step": step, "content": content}


def create_step_complete_event(step: str, artifact_id: str) -> dict:
    return {"event": "step_complete", "step": step, "artifact_id": artifact_id}


def create_generation_complete_event(pipeline_id: str, artifact_count: int) -> dict:
    return {
        "event": "generation_complete",
        "pipeline_id": pipeline_id,
        "artifact_count": artifact_count,
    }


def create_error_event(message: str) -> dict:
    return {"event": "error", "message": message}
