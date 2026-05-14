# AI WebSearch MCP

A provider-swappable WebSearch MCP server for AI agents.

It gives Claude Desktop, Cursor, Hermes, OpenClaw bridges, and other MCP clients a
single stable interface for web search, URL fetch, cited answers, and provider
diagnostics.

## Quick Start

```bash
uvx ai-websearch-mcp doctor
```

Add at least one provider key:

```bash
export BRAVE_SEARCH_API_KEY="..."
# or
export TAVILY_API_KEY="..."
```

Run a one-off search:

```bash
uvx ai-websearch-mcp search "latest MCP Python SDK docs" --provider brave
```

Run as an MCP stdio server:

```bash
uvx ai-websearch-mcp serve
```

## MCP Tools

| Tool | Purpose |
| --- | --- |
| `web_search` | Returns normalized `title/url/snippet/rank/provider` results. |
| `web_fetch` | Fetches URLs and returns cleaned text/markdown documents. |
| `web_answer` | Returns a cited answer from answer-capable providers. |
| `provider_status` | Shows provider tier, capability, missing env vars, and errors. |

## Provider Tiers

| Tier | Providers | Contract |
| --- | --- | --- |
| `core` | Brave, Tavily, Exa, Firecrawl | Stable v1 adapters with contract tests. |
| `local` | SearXNG, native fetch | Free/self-hosted or local-only, best effort where upstream varies. |
| `answer` | OpenAI, Anthropic, Perplexity, Linkup | Registered as answer providers, not raw search providers. |
| `experimental` | Parallel, Serper, SerpApi, SearchAPI.io | Tracked for comparison and adapter contribution. |

`web_search`, `web_fetch`, and `web_answer` are intentionally separate. Search APIs
return candidates. Fetch APIs return source text. Answer APIs run model-backed
retrieval and return citations. Mixing these makes agents harder to debug.

## Configuration

Environment variables override `config.toml`.

```bash
export AI_WEBSEARCH_CONFIG="$HOME/.config/ai-websearch-mcp/config.toml"
export BRAVE_SEARCH_API_KEY="..."
export TAVILY_API_KEY="..."
export EXA_API_KEY="..."
export FIRECRAWL_API_KEY="..."
export SEARXNG_URL="http://localhost:8080"
```

See [`config.example.toml`](config.example.toml) and [examples](examples/).

## Security Defaults

`web_fetch` rejects non-HTTP URLs, localhost, loopback, private IP ranges, and
unsupported content types. It also enforces timeouts, redirect validation, and output
truncation. Provider errors are returned as structured payloads so agents know what
failed and how to recover.

## Development

```bash
uv sync --extra dev
uv run --extra dev pytest
uv run ai-websearch-mcp doctor
```
