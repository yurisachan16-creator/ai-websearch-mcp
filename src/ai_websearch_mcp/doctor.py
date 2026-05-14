"""Doctor diagnostics for installation and provider configuration."""

from __future__ import annotations

import platform
from typing import Optional

from ai_websearch_mcp.providers.registry import ProviderRegistry


def build_doctor_report(*, registry: Optional[ProviderRegistry] = None) -> str:
    registry = registry or ProviderRegistry.default()
    lines = [
        "AI WebSearch MCP Doctor",
        f"Python: {platform.python_version()}",
        "",
        "Providers:",
    ]
    for status in registry.statuses():
        marker = "ok" if status["available"] else "missing"
        capabilities = ", ".join(status["capabilities"]) or "(none)"
        missing = f" missing={','.join(status['missing_env'])}" if status["missing_env"] else ""
        lines.append(f"- {status['name']} [{status['tier']}] {marker}: {capabilities}{missing}")
    return "\n".join(lines)

