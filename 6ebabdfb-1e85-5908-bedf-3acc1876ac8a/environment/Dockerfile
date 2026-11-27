# syntax=docker/dockerfile:1.12@sha256:93bfd3b68c109427185cd78b4779fc82b484b0b7618e36d0f104d4d801e66d25
# The files stage gathers the client, the specification and a sample world; the runtime
# stage copies them in with the same owners and modes.
FROM python:3.13-slim-bookworm@sha256:e32be0e55814a08977501ca863271d9bd02443710db8f2afaf8372e2c4508530 AS files
SHELL ["bash", "-o", "pipefail", "-c"]
COPY client/ward-cli /stage/bin/ward-cli
COPY docs /stage/app/docs
COPY sample /stage/app/sample
RUN chmod 0755 /stage/bin/ward-cli && mkdir -p /stage/app/out

FROM python:3.13-slim-bookworm@sha256:e32be0e55814a08977501ca863271d9bd02443710db8f2afaf8372e2c4508530
SHELL ["bash", "-o", "pipefail", "-c"]
ENV PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    WARDD_URL=http://wardd:8080

# The agent runs as uid 1000 (task.toml [agent] user), so it needs an account with a
# home of its own and a writable out/ for its findings.
RUN groupadd --gid 1000 ward && useradd --uid 1000 --gid 1000 --create-home ward

# Every path here is relative to the working directory: the image root until WORKDIR
# names the agent's directory; a --from source is relative to the root of its stage. The
# client goes on the command path first. The agent container holds the client, the
# specification and a sample world. It never holds the engine: .dockerignore keeps
# wardd/ out of this build context.
COPY --from=files stage/bin/ward-cli usr/local/bin/ward-cli
WORKDIR app
COPY --from=files --chown=1000:1000 stage/app/docs docs
COPY --from=files --chown=1000:1000 stage/app/sample sample
COPY --from=files --chown=1000:1000 stage/app/out out
RUN chown 1000:1000 .
# The image runs as the unprivileged agent user, the same user as [agent].user in task.toml.
USER 1000:1000
CMD ["sleep", "infinity"]
