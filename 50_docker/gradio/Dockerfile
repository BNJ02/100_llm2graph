FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY main.py gradio_planning.py agent_planification.py ./
EXPOSE 7860
CMD ["python", "main.py"]
