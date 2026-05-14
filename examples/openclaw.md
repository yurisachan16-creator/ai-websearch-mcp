# OpenClaw Example

OpenClaw currently has a built-in `web_search` placeholder and no native MCP client in
the inspected version. Use this server through a lightweight MCP bridge, or add MCP
client support to OpenClaw as a separate integration task.

Bridge target:

```bash
uvx ai-websearch-mcp serve
```

Expected OpenClaw mapping:

| OpenClaw tool | MCP tool |
| --- | --- |
| `web_search` | `web_search` |
| `fetch_page` / `extract_article` | `web_fetch` |
| future cited answer tool | `web_answer` |

Keep provider credentials outside Discord-visible logs. Pass keys through the bridge
environment, not through chat commands.
