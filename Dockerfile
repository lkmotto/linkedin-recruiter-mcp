FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml ./
RUN pip install --no-cache-dir fastmcp httpx

COPY src/linkedin_mcp.py ./linkedin_mcp.py

EXPOSE 8080
ENV MCP_TRANSPORT=streamable-http
ENV PORT=8080

CMD ["python", "linkedin_mcp.py"]
