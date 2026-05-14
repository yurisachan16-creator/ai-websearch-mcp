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
| `web_search` | `web_search_tool` |
| `fetch_page` / `extract_article` | `web_fetch_tool` |
| future cited answer tool | `web_answer_tool` |

Keep provider credentials outside Discord-visible logs. Pass keys through the bridge
environment, not through chat commands.
