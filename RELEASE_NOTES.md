# AI WebSearch MCP v0.1.0

This is the first alpha release of `ai-websearch-mcp`, a provider-swappable WebSearch MCP server for AI agents.

## What Works

- Standard MCP stdio server.
- Four stable tool names:
  - `web_search`
  - `web_fetch`
  - `web_answer`
  - `provider_status`
- Safe native URL fetching for public HTTP/HTTPS pages.
- Provider diagnostics that show missing environment variables and capabilities.
- Search adapters for Brave Search API, Tavily, Exa, Firecrawl, and SearXNG.
- Hermes-Agent integration verified with `mcp_ai_websearch_*` tool registration.

## Install

From a release wheel:

```bash
uv tool install ./ai_websearch_mcp-0.1.0-py3-none-any.whl
ai-websearch-mcp doctor
ai-websearch-mcp serve
```

After PyPI publication:

```bash
uvx ai-websearch-mcp doctor
uvx ai-websearch-mcp serve
```

For real search, configure at least one provider key:

```bash
export BRAVE_SEARCH_API_KEY="..."
# or
export TAVILY_API_KEY="..."
```

## MCP Tools

| Tool | Status |
| --- | --- |
| `provider_status` | Verified |
| `web_fetch` | Verified with `native` provider |
| `web_search` | Verified error behavior without keys; real results require provider credentials |
| `web_answer` | Interface present; answer provider depth is alpha |

## Verification

- `uv run --extra dev pytest`: 23 passing tests.
- `uv build`: wheel and source distribution built.
- Direct MCP smoke test passed.
- Hermes-Agent discovery and handler smoke test passed.

## Known Limits

- Alpha quality.
- Stdio transport only.
- Real search requires provider credentials or SearXNG.
- Answer providers and experimental providers are not all production-grade.
- No hosted service, OAuth flow, or remote HTTP MCP endpoint in this release.
