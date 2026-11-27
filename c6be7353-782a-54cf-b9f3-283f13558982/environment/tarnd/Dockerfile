# syntax=docker/dockerfile:1.12@sha256:93bfd3b68c109427185cd78b4779fc82b484b0b7618e36d0f104d4d801e66d25
# The srv stage gathers the engine and the service; the runtime stage copies them in and
# runs the service as the unprivileged tarnd user, which owns /results, the call-log volume.
FROM python:3.13-slim-bookworm@sha256:e32be0e55814a08977501ca863271d9bd02443710db8f2afaf8372e2c4508530 AS srv
COPY engine /srv/engine
COPY server.py dbshape.py /srv/

FROM python:3.13-slim-bookworm@sha256:e32be0e55814a08977501ca863271d9bd02443710db8f2afaf8372e2c4508530
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
ENV PYTHONDONTWRITEBYTECODE=1 TARND_PORT=8080 TARND_BUDGET=250 TARND_LOG=/results/calls.jsonl
RUN groupadd --gid 1500 tarnd \
    && useradd --uid 1500 --gid 1500 --no-create-home --shell /usr/sbin/nologin tarnd \
    && install -d -m 0755 -o 1500 -g 1500 /results
WORKDIR /srv
COPY --from=srv /srv /srv
EXPOSE 8080
USER 1500:1500
CMD ["python3", "/srv/server.py"]
