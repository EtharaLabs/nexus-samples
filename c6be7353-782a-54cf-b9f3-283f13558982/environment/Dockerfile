# syntax=docker/dockerfile:1.12@sha256:93bfd3b68c109427185cd78b4779fc82b484b0b7618e36d0f104d4d801e66d25
# The files stage gathers the client, the specification and the sample data; the runtime
# stage copies them in with the same owners and modes.
FROM python:3.13-slim-bookworm@sha256:e32be0e55814a08977501ca863271d9bd02443710db8f2afaf8372e2c4508530 AS files
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
COPY docs /stage/app/docs
COPY sample /stage/app/sample
COPY client/tarn-cli /stage/bin/tarn-cli
RUN chmod 0755 /stage/bin/tarn-cli && mkdir -p /stage/app/out

FROM python:3.13-slim-bookworm@sha256:e32be0e55814a08977501ca863271d9bd02443710db8f2afaf8372e2c4508530
LABEL org.opencontainers.image.source="https://github.com/ethara-ai/nexus"
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
ENV PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    TARND_URL=http://tarnd:8080

RUN groupadd --gid 1000 tarn && useradd --uid 1000 --gid 1000 --create-home tarn

# The agent's container holds the client, the specification and the sample data.
# It never holds the engine: environment/.dockerignore keeps tarnd/ out of this
# build context, so there is nothing here to copy even by accident.
WORKDIR /app
COPY --from=files --chown=1000:1000 /stage/app/docs /app/docs
COPY --from=files --chown=1000:1000 /stage/app/sample /app/sample
COPY --from=files --chown=1000:1000 /stage/app/out /app/out
COPY --from=files --chown=1000:1000 /stage/bin/tarn-cli /usr/local/bin/tarn-cli
# The image runs as the unprivileged agent user, the same user as [agent].user in task.toml.
USER 1000:1000
CMD ["sleep", "infinity"]
