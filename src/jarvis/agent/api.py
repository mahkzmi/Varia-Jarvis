"""Framework-neutral adapter helpers for a future FastAPI/Django endpoint."""
from .models import AgentRequest

def handle_chat_payload(agent, payload: dict) -> dict:
    """Validate the minimal transport contract and return JSON-serializable output."""
    if not isinstance(payload, dict):
        raise ValueError("Request body must be a JSON object")
    text = payload.get("message")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("'message' must be a non-empty string")
    context = payload.get("context", {})
    if not isinstance(context, dict):
        raise ValueError("'context' must be a JSON object")
    request = AgentRequest(text=text.strip(), farm_id=str(payload.get("farm_id", "default")),
                           session_id=str(payload.get("session_id", "default")),
                           language=payload.get("language"), context=context)
    return agent.respond(request).to_dict()
