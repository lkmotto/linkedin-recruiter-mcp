# LinkedIn Recruiter MCP

FastMCP server for posting to LinkedIn with a pre-existing token from Doppler.

## Prerequisites

- Doppler project `motto` must include:
  - `LINKEDIN_ACCESS_TOKEN`
  - `LINKEDIN_PERSON_URN` (format: `urn:li:person:XXXX`)
- Python 3.11+
- `uv`

## Setup

```bash
uv venv
uv pip install fastmcp httpx
```

## Run locally

```bash
doppler run -- python linkedin_mcp.py
```

## MCP client config (Factory / Claude)

```json
{
  "mcpServers": {
    "linkedin-recruiter": {
      "command": "doppler",
      "args": [
        "run",
        "--project",
        "motto",
        "--",
        "python",
        "C:\\Users\\lkmot\\dev\\linkedin-mcp\\linkedin_mcp.py"
      ]
    }
  }
}
```

## Smoke test order

1. `get_profile`
2. `create_post`
3. `delete_post`

## Northflank deployment

- Service URL: `https://http--linkedin-recruiter-mcp--hq2dk45g4bfc.code.run`
- MCP endpoint: `https://http--linkedin-recruiter-mcp--hq2dk45g4bfc.code.run/mcp`

### Remote MCP client config (HTTP)

```json
{
  "mcpServers": {
    "linkedin-recruiter-remote": {
      "type": "http",
      "url": "https://http--linkedin-recruiter-mcp--hq2dk45g4bfc.code.run/mcp"
    }
  }
}
```
