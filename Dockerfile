FROM python:3.15-slim

RUN useradd --create-home --uid 10001 helpdesk && mkdir /dados && chown helpdesk /dados

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

ARG SERVICO
COPY app ./app
COPY servicos/__init__.py ./servicos/__init__.py
COPY servicos/${SERVICO} ./servicos/${SERVICO}

USER helpdesk
ENV MODULO=servicos.${SERVICO}.main:app \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn \"$MODULO\" --host 0.0.0.0 --port 8000"]
