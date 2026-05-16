FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN apt-get update && apt-get install -y ffmpeg && rm -rf /var/lib/apt/lists/*

COPY . .

RUN mkdir -p outputs samples

EXPOSE 8000

CMD ["uvicorn", "gateway.api:app", "--host", "0.0.0.0", "--port", "8000"]
