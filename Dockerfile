FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml ./
RUN pip install --no-cache-dir fastmcp httpx

COPY linkedin_mcp.py ./

CMD ["python", "linkedin_mcp.py"]
