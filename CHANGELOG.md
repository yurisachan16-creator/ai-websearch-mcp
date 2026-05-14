# Changelog

All notable changes to this project are documented here.

## v0.1.0 - 2026-05-14

Initial alpha release.

### Added

- MCP stdio server with four stable tools:
  - `web_search`
  - `web_fetch`
  - `web_answer`
  - `provider_status`
- Provider registry with core, local, answer, and experimental provider tiers.
- Core provider adapters for Brave Search API, Tavily, Exa, and Firecrawl.
- Local `native` fetch provider with SSRF protection, redirect validation, content limits, MIME checks, timeout handling, and HTML cleanup.
- SearXNG adapter for self-hosted search.
- Structured result models for search results, fetched documents, cited answers, provider status, and tool errors.
- CLI commands:
  - `ai-websearch-mcp serve`
  - `ai-websearch-mcp doctor`
  - `ai-websearch-mcp search`
  - `ai-websearch-mcp providers`
- Example MCP configs for Claude Desktop, Cursor, Hermes, and OpenClaw bridge usage.
- Test coverage for model normalization, provider selection, config precedence, structured errors, security checks, and MCP tool names.

### Verified

- `uv run --extra dev pytest`: 23 passing tests.
- `uv build`: wheel and source distribution build successfully.
- Direct MCP smoke test:
  - Lists `web_search`, `web_fetch`, `web_answer`, and `provider_status`.
  - Calls `provider_status` successfully.
  - Fetches `https://example.com` with the `native` provider.
  - Returns structured `no_provider_available` when search is called without provider keys.
- Hermes-Agent integration:
  - Registers as `ai-websearch`.
  - Discovers exactly four prefixed tools.
  - Calls `provider_status` and `web_fetch` successfully.

### Known Limits

- This is an alpha release.
- Real `web_search` requires at least one provider key or a reachable SearXNG instance.
- `web_answer` provider integrations are scaffolded, but model-backed answer providers are not all production-ready.
- Experimental providers are documented for contribution and comparison, not recommended as the default release path.
- No HTTP transport is included yet. v0.1.0 is stdio-only.
