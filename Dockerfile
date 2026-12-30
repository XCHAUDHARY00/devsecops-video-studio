FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt requirements.lock ./
RUN pip install --no-cache-dir -r requirements.txt -c requirements.lock && groupadd -r studio && useradd -r -g studio studio
COPY studio ./studio
USER studio
CMD ["uvicorn", "studio.api:app", "--host", "0.0.0.0", "--port", "8000"]
