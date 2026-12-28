# rúas MCP

[rúas](https://ruas.xoa.dev) turns an address in Spain, as someone wrote or dictated it, into its
official form, with its postal code and its point on the map, and says what to check in it. It works
from official sources, in the languages of Spain.

This repository explains how to connect it to AI agents, to n8n and to Power Platform. rúas is a
hosted service: there is nothing to install, and its code is not here.

## Connect your agent

The MCP server is remote, over Streamable HTTP:

```
https://ruas.xoa.dev/mcp
```

It works without a key, to try it. [With a key](https://ruas.xoa.dev/api/), which goes in the
`X-Api-Key` header, the limits are higher.

### Claude

In `claude.ai/customize/connectors`, select **Add**, then **Add custom connector**, and enter the
address of the server. With a key, choose **API key** as the sign-in method and send it as
`x-api-key`. On Team and Enterprise plans, an owner adds it in the organization's settings.

[Claude's documentation](https://claude.com/docs/connectors/custom/remote-mcp)

### Claude Code

```bash
claude mcp add --transport http ruas https://ruas.xoa.dev/mcp
```

With a key:

```bash
claude mcp add --transport http ruas https://ruas.xoa.dev/mcp --header "X-Api-Key: YOUR_KEY"
```

[Claude Code's documentation](https://code.claude.com/docs/en/mcp)

### Cursor

In `~/.cursor/mcp.json`, or in `.cursor/mcp.json` for a single project:

```json
{
  "mcpServers": {
    "ruas": {
      "url": "https://ruas.xoa.dev/mcp"
    }
  }
}
```

With a key in the `RUAS_API_KEY` environment variable, add this next to `url`:

```json
"headers": { "X-Api-Key": "${env:RUAS_API_KEY}" }
```

[Cursor's documentation](https://cursor.com/docs/mcp)

### VS Code

For GitHub Copilot, in `~/.copilot/mcp-config.json`, or in `.mcp.json` at the root of a workspace:

```json
{
  "mcpServers": {
    "ruas": {
      "type": "http",
      "url": "https://ruas.xoa.dev/mcp",
      "tools": ["*"]
    }
  }
}
```

With a key in the `RUAS_API_KEY` environment variable, add this next to `url`:

```json
"headers": { "X-Api-Key": "${RUAS_API_KEY}" }
```

[VS Code's documentation](https://code.visualstudio.com/docs/copilot/reference/mcp-configuration)

## Validate a Google Sheet with n8n

[`n8n/validate-addresses-google-sheets.json`](n8n/validate-addresses-google-sheets.json) is an n8n
workflow that checks the addresses in a Google Sheet, writes the result in each row and copies to
another tab the ones a person has to confirm or fix. Import it into n8n and follow the note on its
canvas.

## Power Automate and Copilot Studio

[`power-platform/`](power-platform/readme.md) has the definition of a connector that validates and
geocodes addresses. It is not in Microsoft's catalogue yet, nor tested on Power Platform.

## Documentation

It is on the website, in Spanish:

- [API and MCP server](https://ruas.xoa.dev/api/): tools, answers, keys and limits. The API is
  compatible with Google's Geocoding and Address Validation.
- [OpenAPI description](https://ruas.xoa.dev/openapi.json), in English.
- [Summary for language models](https://ruas.xoa.dev/llms.txt), in English.

## License

What is in this repository is under the [Apache License 2.0](LICENSE). The service has its own
[terms of use](https://ruas.xoa.dev/condiciones/), in Spanish.
