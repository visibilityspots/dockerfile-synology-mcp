# rafalr100/synology-mcp publishes no image for network use, so this repo builds one.
#
# Pinned to a commit rather than the v0.4.0 tag: upstream has moved on past that
# tag without cutting a new one, and a floating branch would make the image
# non-reproducible. The version in upstream's pyproject.toml at that commit is the
# version of this image (v<version>-<build>).
FROM python:3.12-slim AS builder

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

ARG SYNOLOGY_MCP_REF=d095c1c38da106983d6fbece26d000bf95ab061a

# git is only needed to fetch the pinned source; it stays out of the final image.
RUN apt-get update \
 && apt-get install -y --no-install-recommends git \
 && rm -rf /var/lib/apt/lists/*

# Local patches on top of the pinned source. git apply fails the build when a patch
# no longer applies, so a ref bump cannot silently drop one.
COPY patches/ /patches/
RUN git clone --quiet https://github.com/rafalr100/synology-mcp /src \
 && git -C /src checkout --quiet "${SYNOLOGY_MCP_REF}" \
 && git -C /src apply --verbose /patches/*.patch

# mcp<2 is not upstream's constraint but this image's. Upstream asks for
# "mcp[cli]>=1.0.0", which now resolves to mcp 2.x, where FastMCP was renamed to
# MCPServer — the import in synology_mcp/app.py then fails at container start with
# ModuleNotFoundError: No module named 'mcp.server.fastmcp'. Drop the pin only
# after upstream migrates.
# certifi floor: Trivy flagged 2026.7.22; pip otherwise keeps any version.
RUN pip install --no-cache-dir --prefix=/install \
      "mcp[cli]>=1.9,<2" \
      "certifi>=2026.10.18" \
      /src

FROM python:3.12-slim AS production

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# The base image lags behind Debian security updates (zlib, apt).
# pip comes with the base image and is all of Trivy's findings on this one; the
# packages are installed in the builder stage, so nothing runs pip here.
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/* \
 && python -m pip uninstall -y pip \
 && useradd -u 1000 -m -s /usr/sbin/nologin synology-mcp

COPY --from=builder /install /usr/local
WORKDIR /app
COPY http_server.py project_tools.py ./

USER synology-mcp
EXPOSE 8080

CMD ["python", "http_server.py"]
