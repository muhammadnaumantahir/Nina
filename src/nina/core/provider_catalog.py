"""Provider and routing-profile catalog for the AI Configuration screen.

Entries come from the gateway's own config files (``config/ai_gateway``) when
they are present, so no vendor is hard-coded in the UI. If the files are not
found (e.g. an installed wheel) a small vendor-neutral fallback is used.
"""
from __future__ import annotations

import json
from pathlib import Path

DEFAULT_DIR = Path(__file__).resolve().parents[3] / "config" / "ai_gateway"

FALLBACK_PROVIDERS = [{'provider_id': 'ollama',
  'display_name': 'Ollama',
  'adapter': 'ollama',
  'provider_type': 'local',
  'credential_required': False},
 {'provider_id': 'colibri',
  'display_name': 'Colibri (disk streaming)',
  'adapter': 'openai_compatible',
  'provider_type': 'local',
  'credential_required': False},
 {'provider_id': 'freellmapi',
  'display_name': 'FreeLLMAPI (local test)',
  'adapter': 'openai_compatible',
  'provider_type': 'cloud',
  'credential_required': True},
 {'provider_id': 'cloud_auto',
  'display_name': 'Nina Auto (cloud providers)',
  'adapter': 'openai_compatible',
  'provider_type': 'cloud',
  'credential_required': False},
 {'provider_id': 'cerebras',
  'display_name': 'Cerebras',
  'adapter': 'openai_compatible',
  'provider_type': 'cloud',
  'credential_required': True},
 {'provider_id': 'zai',
  'display_name': 'Z.ai',
  'adapter': 'openai_compatible',
  'provider_type': 'cloud',
  'credential_required': True},
 {'provider_id': 'nvidia',
  'display_name': 'NVIDIA NIM',
  'adapter': 'openai_compatible',
  'provider_type': 'cloud',
  'credential_required': True},
 {'provider_id': 'cohere',
  'display_name': 'Cohere',
  'adapter': 'openai_compatible',
  'provider_type': 'cloud',
  'credential_required': True},
 {'provider_id': 'huggingface',
  'display_name': 'Hugging Face',
  'adapter': 'openai_compatible',
  'provider_type': 'cloud',
  'credential_required': True},
 {'provider_id': 'cloudflare',
  'display_name': 'Cloudflare Workers AI',
  'adapter': 'openai_compatible',
  'provider_type': 'cloud',
  'credential_required': True},
 {'provider_id': 'openai',
  'display_name': 'OpenAI',
  'adapter': 'openai_compatible',
  'provider_type': 'cloud',
  'credential_required': True},
 {'provider_id': 'groq',
  'display_name': 'Groq',
  'adapter': 'openai_compatible',
  'provider_type': 'cloud',
  'credential_required': True},
 {'provider_id': 'openrouter',
  'display_name': 'OpenRouter',
  'adapter': 'openai_compatible',
  'provider_type': 'cloud',
  'credential_required': True},
 {'provider_id': 'together',
  'display_name': 'Together AI',
  'adapter': 'openai_compatible',
  'provider_type': 'cloud',
  'credential_required': True},
 {'provider_id': 'deepseek',
  'display_name': 'DeepSeek',
  'adapter': 'openai_compatible',
  'provider_type': 'cloud',
  'credential_required': True},
 {'provider_id': 'mistral',
  'display_name': 'Mistral',
  'adapter': 'openai_compatible',
  'provider_type': 'cloud',
  'credential_required': True},
 {'provider_id': 'anthropic',
  'display_name': 'Anthropic',
  'adapter': 'anthropic',
  'provider_type': 'cloud',
  'credential_required': True},
 {'provider_id': 'google_gemini',
  'display_name': 'Google Gemini',
  'adapter': 'google_gemini',
  'provider_type': 'cloud',
  'credential_required': True},
 {'provider_id': 'custom_openai_compatible',
  'display_name': 'Custom OpenAI-compatible endpoint',
  'adapter': 'openai_compatible',
  'provider_type': 'cloud',
  'credential_required': False}]
FALLBACK_PROFILES = [
    {"profile_id": "local_first", "display_name": "Local First",
     "description": "Prefer local models. Nothing is sent to a cloud provider unless remote fallback is enabled."},
    {"profile_id": "balanced", "display_name": "Balanced",
     "description": "Choose between local and cloud models based on the request."},
    {"profile_id": "cloud_first", "display_name": "Cloud First",
     "description": "Prefer cloud models and fall back to local ones."},
]
_PROFILE_ORDER = ["local_first", "balanced", "cloud_first"]


def _read(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def load_providers(directory: Path | None = None) -> list[dict]:
    data = _read((directory or DEFAULT_DIR) / "provider_catalog.json")
    rows = data.get("providers") if isinstance(data, dict) else None
    out = []
    for r in rows or []:
        if isinstance(r, dict) and r.get("provider_id") and r.get("display_name"):
            out.append({
                "provider_id": str(r["provider_id"]),
                "display_name": str(r["display_name"]),
                "adapter": str(r.get("adapter", "")),
                "provider_type": "local" if r.get("provider_type") == "local" else "cloud",
                "credential_required": bool(r.get("credential_required", False)),
            })
    return out or [dict(p) for p in FALLBACK_PROVIDERS]


def load_profiles(directory: Path | None = None) -> list[dict]:
    folder = (directory or DEFAULT_DIR) / "routing_profiles"
    out = []
    if folder.is_dir():
        for f in sorted(folder.glob("*.json")):
            r = _read(f)
            if isinstance(r, dict) and r.get("profile_id"):
                out.append({
                    "profile_id": str(r["profile_id"]),
                    "display_name": str(r.get("display_name", r["profile_id"])),
                    "description": str(r.get("description", "")),
                })
    if not out:
        return [dict(p) for p in FALLBACK_PROFILES]
    out.sort(key=lambda p: _PROFILE_ORDER.index(p["profile_id"]) if p["profile_id"] in _PROFILE_ORDER else 99)
    return out
