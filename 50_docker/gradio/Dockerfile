FROM python:3.12-slim

WORKDIR /app

# Dépendances système pour le driver Neo4j
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copier tout le code applicatif
COPY main.py gradio_planning.py agent_planification.py mcp_planning_tools.py ./
COPY darwin-planning-agent/ ./darwin-planning-agent/

EXPOSE 7860

CMD ["python", "main.py"]
