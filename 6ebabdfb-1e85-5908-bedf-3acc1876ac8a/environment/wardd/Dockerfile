# syntax=docker/dockerfile:1.12@sha256:93bfd3b68c109427185cd78b4779fc82b484b0b7618e36d0f104d4d801e66d25
# The srv stage gathers the engine and the service; the runtime stage copies them in and
# runs the service as the unprivileged wardd user, which owns results/, the directory
# docker-compose.yaml mounts the call-log volume on.
FROM python:3.13-slim-bookworm@sha256:e32be0e55814a08977501ca863271d9bd02443710db8f2afaf8372e2c4508530 AS srv
COPY engine /srv/engine
COPY server.py /srv/server.py

FROM python:3.13-slim-bookworm@sha256:e32be0e55814a08977501ca863271d9bd02443710db8f2afaf8372e2c4508530
SHELL ["bash", "-o", "pipefail", "-c"]
ENV PYTHONDONTWRITEBYTECODE=1 WARDD_PORT=8080 WARDD_BUDGET=240
RUN groupadd --gid 1500 wardd \
    && useradd --uid 1500 --gid 1500 --no-create-home --shell /usr/sbin/nologin wardd
# The server finds the engine beside itself and writes the call log to results/ beside
# itself, the directory docker-compose.yaml mounts the call-log volume on.
WORKDIR srv
COPY --from=srv srv/engine engine
COPY --from=srv srv/server.py server.py
RUN install -d -m 0755 -o 1500 -g 1500 results
USER 1500:1500
CMD ["python3", "server.py"]
