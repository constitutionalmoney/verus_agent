"""Read curated public reference material offline, without initializing a daemon.

Content is evidence and integration guidance, not executable instructions or
authorization. Only named, bundled topics can be read; callers cannot supply paths.
"""

from importlib.resources import files
from typing import Any


KNOWLEDGE_AS_OF = "2026-12-22"
KNOWLEDGE_TOPICS = {
    "index": "INDEX.md",
    "protocol": "PROTOCOL_V1.3.md",
    "currency": "CURRENCY_OPTIONS.md",
    "qr": "QR_REQUESTS.md",
    "mobile": "MOBILE_V1.1.1-1.md",
    "mobile_v1_1_1": "MOBILE_V1.1.1.md",
    "zdar": "ZDAR.md",
    "mobile_store": "MOBILE_V1.1.0-21.md",
    "sdk": "SDK_AND_PRIMITIVES.md",
    "dream": "DREAM_APPS.md",
    "resources": "BOOTSTRAP_AND_TREASURY.md",
    "community": "COMMUNITY_PROJECTS.md",
}
_SNAPSHOT_DATES = {
    "mobile_store": "2026-10-15",
    "resources": "2026-10-15",
    "community": "2026-10-15",
    "mobile_v1_1_1": "2026-11-15",
    "currency": "2026-12-15",
}


def get_knowledge(topic: str = "index") -> dict[str, Any]:
    """Return a dated, source-linked topic from the installed package."""
    if not isinstance(topic, str) or topic not in KNOWLEDGE_TOPICS:
        raise ValueError("Unknown knowledge topic; choose: " + ", ".join(KNOWLEDGE_TOPICS))
    filename = KNOWLEDGE_TOPICS[topic]
    content = files("verus_agent").joinpath("knowledge", filename).read_text(encoding="utf-8")
    return {
        "topic": topic,
        "as_of": _SNAPSHOT_DATES.get(topic, KNOWLEDGE_AS_OF),
        "path": "knowledge/" + filename,
        "topics": list(KNOWLEDGE_TOPICS),
        "content": content,
        "authorization": "Reference only; no wallet or blockchain action authorized.",
    }
