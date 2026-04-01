FROM python:3.13.4-alpine3.22 AS builder

ENV PYTHONUNBUFFERED=1

RUN python -m venv /venv
ENV PATH="/venv/bin:$PATH"

WORKDIR /build
COPY pyproject.toml README.md ./
COPY app ./app

ARG DEV=false
RUN pip install --upgrade pip && \
    if [ "$DEV" = "true" ] ; then \
      pip install --no-cache-dir .[dev] ; \
    else \
      pip install --no-cache-dir . ; \
    fi

FROM python:3.13.4-alpine3.22

ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

RUN apk add --no-cache postgresql-libs

COPY --from=builder /venv /venv
COPY app /app
COPY scripts /scripts

RUN chmod -R +x /scripts && \
    adduser --disabled-password --no-create-home appuser && \
    mkdir -p /app/var && \
    chown -R appuser:appuser /app /scripts

WORKDIR /app
ENV PATH="/scripts:/venv/bin:$PATH"
USER appuser

CMD ["run.sh"]
