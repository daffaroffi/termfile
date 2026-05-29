# termfile - terminal file manager for servers
FROM python:3.12-slim

# Non-interactive operation by default
ENV PYTHONUNBUFFERED=1 \
    TERMFILE_NON_INTERACTIVE=1

WORKDIR /app

# Install the package (stdlib-only runtime; no OS packages needed)
COPY . .
RUN pip install --no-cache-dir .

# Volumes the user typically mounts
VOLUME ["/data", "/root"]

ENTRYPOINT ["termfile"]
CMD ["/data"]
