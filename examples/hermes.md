# Hermes Example

Hermes already has mature built-in web tools. Use this MCP server when you want a
separate, provider-swappable MCP package shared with other clients.

```bash
hermes mcp add ai-websearch --command uvx --args ai-websearch-mcp --args serve --env BRAVE_SEARCH_API_KEY=your-key
hermes mcp test ai-websearch
```

If your Hermes version expects manual config, add an MCP stdio server with:

```yaml
mcp_servers:
  ai-websearch:
    command: uvx
    args: ["ai-websearch-mcp", "serve"]
    env:
      BRAVE_SEARCH_API_KEY: your-key
```
