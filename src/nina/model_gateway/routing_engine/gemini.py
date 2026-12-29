"""Rank discoverable Gemini chat models without trusting provider names as URLs."""

import re

_MODEL = re.compile(r"gemini-[a-z0-9][a-z0-9.-]{0,119}", re.ASCII)
_SPECIAL = re.compile(
    r"(?:^|-)(?:image|tts|audio|live|embedding|robotics|computer-use|native)(?:-|$)"
)


def gemini_chat_models(rows):
    models = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = row.get("name")
        methods = row.get("supportedGenerationMethods")
        if not isinstance(name, str) or not isinstance(methods, list):
            continue
        name = name.removeprefix("models/")
        if _MODEL.fullmatch(name) and "generateContent" in methods and not _SPECIAL.search(name):
            models.add(name)

    def rank(name):
        version = re.match(r"gemini-(\d+)(?:\.(\d+))?", name)
        major, minor = (int(v or 0) for v in version.groups()) if version else (0, 0)
        tier = 0 if "flash" in name and "lite" not in name else 1 if "flash" in name else 2
        preview = any(tag in name for tag in ("preview", "experimental", "-exp", "-latest"))
        return preview, tier, -major, -minor, name

    return sorted(models, key=rank)
