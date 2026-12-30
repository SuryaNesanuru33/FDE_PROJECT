FROM python:3.13-slim@sha256:8ecf205d1da0963036b80808e1d91b2a92c6eb305ecf9e663b5b4934e33d0f1f AS base
FROM base AS build
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt
FROM base
COPY --from=build /install /usr/local
WORKDIR /desk
COPY api api
COPY customers customers
COPY migrations migrations
COPY eval eval
COPY tests tests
COPY scripts scripts
COPY mock-northwind mock-northwind
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
USER 10001:10001
CMD ["uvicorn","api.main:app","--host","0.0.0.0","--no-access-log"]
