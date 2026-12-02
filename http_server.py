"""Serve rafalr100/synology-mcp over streamable-http instead of stdio.

Upstream ships a stdio server: `python -m synology_mcp` calls `mcp.run()` with no
transport, which speaks stdio on a pipe. That is right for a desktop client that
spawns the process, not for a client that connects to a URL over the network.

Importing `synology_mcp.tools` is what registers upstream's 71 tools on the shared
FastMCP instance; `project_tools` adds two local ones (73 in total). The import is
the side effect, so it stays even though the name is never used.
"""

from os import environ

from mcp.server.transport_security import TransportSecuritySettings

from synology_mcp import tools  # noqa: F401  (import registers all tools)
import project_tools  # noqa: F401  (local: get/rebuild_docker_project, see the module)
from synology_mcp.app import mcp

# FastMCP reads these off its Settings object, not off run(). It also honours
# FASTMCP_HOST / FASTMCP_PORT, but setting them here keeps the container's
# contract in one place.
mcp.settings.host = environ.get("SYNOLOGY_MCP_HOST", "0.0.0.0")
mcp.settings.port = int(environ.get("SYNOLOGY_MCP_PORT", "8080"))

# DNS rebinding protection. The SDK turns this on by default with allowed_hosts of
# 127.0.0.1/localhost only, so every request arriving under a real hostname is
# answered 421 Misdirected Request — from the server, not from the reverse proxy,
# which makes it look like a routing fault. Behind a proxy the Host header is the
# public name, so that is what has to be listed.
#
# Matching is exact, or a "host:*" pattern that accepts any port; there is no
# general wildcard. Comma-separate SYNOLOGY_MCP_ALLOWED_HOSTS to allow more than
# one — adding "<host-ip>:*" is what makes a direct curl at the container work
# when the proxy itself is the suspect. Setting it to "*" turns the protection off.
_allowed = [h.strip() for h in environ.get("SYNOLOGY_MCP_ALLOWED_HOSTS", "").split(",") if h.strip()]

if _allowed == ["*"]:
    mcp.settings.transport_security = TransportSecuritySettings(
        enable_dns_rebinding_protection=False,
    )
elif _allowed:
    mcp.settings.transport_security = TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        # Both spellings: a proxy forwards the bare name, a direct call carries a port.
        allowed_hosts=_allowed + [f"{h}:*" for h in _allowed if not h.endswith(":*")],
        allowed_origins=[f"https://{h}" for h in _allowed if not h.endswith(":*")],
    )

if __name__ == "__main__":
    # Mounts at /mcp.
    mcp.run(transport="streamable-http")
