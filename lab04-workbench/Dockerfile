FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev && useradd -m -u 10001 workbench
COPY . .
RUN mkdir -p /app/runtime /vault /index && chown -R workbench:workbench /app/runtime /vault /index /app/kb-vault
USER workbench
EXPOSE 8501
VOLUME ["/app/runtime", "/vault", "/index"]
ENV STREAMLIT_SERVER_ADDRESS=0.0.0.0
CMD ["uv","run","--no-sync","streamlit","run","streamlit_app.py","--server.address=0.0.0.0"]
