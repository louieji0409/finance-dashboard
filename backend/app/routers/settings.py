"""Settings router — lets the desktop app configure the AI engine in-app."""

from typing import Optional

from fastapi import APIRouter
from pydantic import BaseModel

from app.services import settings_store

router = APIRouter()


class SettingsOut(BaseModel):
    model: str
    company_name: str
    company_context: str
    api_key_set: bool
    api_key_masked: str


class SettingsUpdate(BaseModel):
    anthropic_api_key: Optional[str] = None
    model: Optional[str] = None
    company_name: Optional[str] = None
    company_context: Optional[str] = None


def _mask(key: str) -> str:
    if not key:
        return ""
    if len(key) <= 8:
        return "•" * len(key)
    return f"{key[:4]}…{key[-4:]}"


def _current() -> SettingsOut:
    s = settings_store.get_settings()
    key = settings_store.get_api_key()
    return SettingsOut(
        model=settings_store.get_model(),
        company_name=s.get("company_name", ""),
        company_context=s.get("company_context", ""),
        api_key_set=bool(key),
        api_key_masked=_mask(key),
    )


@router.get("/", response_model=SettingsOut)
def get_settings():
    """Return current settings. The raw API key is never returned — only whether
    it is set, plus a masked preview."""
    return _current()


@router.put("/", response_model=SettingsOut)
def update_settings(payload: SettingsUpdate):
    patch = payload.model_dump(exclude_unset=True)
    # An explicit empty string clears the stored key; otherwise ignore blanks so
    # the masked placeholder from the UI doesn't overwrite a real key.
    if patch.get("anthropic_api_key") is None:
        patch.pop("anthropic_api_key", None)
    settings_store.save_settings(patch)
    return _current()


@router.post("/test")
def test_connection():
    """Make a tiny model call to verify the key and model work."""
    from app.services import ai_extraction

    try:
        client = ai_extraction._client()
        resp = client.messages.create(
            model=settings_store.get_model(),
            max_tokens=8,
            messages=[{"role": "user", "content": "Reply with the single word OK."}],
        )
        text = next((b.text for b in resp.content if b.type == "text"), "")
        return {"ok": True, "reply": text.strip()}
    except ai_extraction.AIConfigError as e:
        return {"ok": False, "error": str(e)}
    except Exception as e:  # surface API errors (bad key, model, network) cleanly
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}
