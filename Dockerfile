# ==========================================
# STAGE 1 - BUILD
# ==========================================

FROM python:3.11-slim AS builder

WORKDIR /build

ENV VIRTUAL_ENV=/opt/venv
ENV PATH="/opt/venv/bin:$PATH"

RUN python -m venv /opt/venv

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt


# ==========================================
# STAGE 2 - RUNTIME
# ==========================================

FROM python:3.11-slim AS runtime

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PATH="/opt/venv/bin:$PATH"

COPY --from=builder /opt/venv /opt/venv

COPY app/ ./app/

RUN useradd --create-home --uid 10001 uniflow

USER uniflow

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]