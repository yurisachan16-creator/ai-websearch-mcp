# Release Checklist

Use this checklist for `v0.1.0` and later releases.

## Local Verification

```bash
uv run --extra dev pytest
uv build
```

Run a direct MCP smoke test:

```bash
uv run ai-websearch-mcp doctor
```

Expected:

- Tests pass.
- Wheel and source distribution build under `dist/`.
- `doctor` reports provider status instead of crashing.

## MCP Smoke

Verify with an MCP client that:

- `list_tools` returns exactly:
  - `web_search`
  - `web_fetch`
  - `web_answer`
  - `provider_status`
- `provider_status` succeeds.
- `web_fetch` with `provider=native` can fetch `https://example.com`.
- `web_search` without keys returns structured `no_provider_available`.

## Hermes Smoke

With `~/.hermes/config.yaml` configured:

```bash
uv run hermes mcp list
uv run hermes mcp test ai-websearch
```

Expected Hermes tool names:

- `mcp_ai_websearch_web_search`
- `mcp_ai_websearch_web_fetch`
- `mcp_ai_websearch_web_answer`
- `mcp_ai_websearch_provider_status`

## GitHub Release

1. Push `main`.
2. Tag the release:

```bash
git tag v0.1.0
git push origin v0.1.0
```

3. Confirm the `Release` workflow uploads:
   - `dist/ai_websearch_mcp-0.1.0-py3-none-any.whl`
   - `dist/ai_websearch_mcp-0.1.0.tar.gz`

4. Mark `v0.1.0` as a pre-release unless all core providers have live smoke evidence.

## PyPI Release

Only publish to PyPI after:

- GitHub release artifacts are correct.
- Package metadata renders correctly.
- At least one real search provider live smoke passes.
- The repository URL in `pyproject.toml` points at the final public repository.
