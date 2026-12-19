FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY the_norka_bot/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY the_norka_bot/ .

CMD ["python", "-m", "bot.main"]
