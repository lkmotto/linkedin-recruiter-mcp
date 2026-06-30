# AGENTS.md for linkedin-recruiter-mcp

## Overview
FastMCP server for posting to LinkedIn with a pre-existing token from Doppler. Provides MCP tools for LinkedIn profile management and post creation/deletion.

## Development

### Setup
```bash
uv sync
```

### Run
```bash
uv run python -m src
```

### Test
```bash
uv run pytest
```

### Lint
```bash
uv run ruff check .
```

### Type Check
```bash
uv run mypy .
```

## Deployment
Deployed to Northflank as an HTTP MCP server. Uses Doppler for secrets management with the `motto-social/prd` project config.
