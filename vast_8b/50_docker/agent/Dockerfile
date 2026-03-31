FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir fastapi uvicorn neo4j openai "langfuse==2.51.4"
COPY darwin_tools.py darwin_agent.py agent_api.py ./
EXPOSE 8200
CMD ["uvicorn", "agent_api:app", "--host", "0.0.0.0", "--port", "8200"]
