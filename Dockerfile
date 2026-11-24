FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Reflex: frontend en 3000, backend (API + WebSocket) en 8000
EXPOSE 3000 8000
CMD ["reflex", "run", "--env", "prod"]
