FROM python:3.12-slim AS base

WORKDIR /app

RUN addgroup --system app && adduser --system --ingroup app app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY ./app ./app

USER app

EXPOSE 8000

CMD ["uvicorn", "--factory", "app:create_app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
