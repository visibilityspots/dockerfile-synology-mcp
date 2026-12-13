"""Local tools on top of upstream's, registered on the same FastMCP instance.

Upstream can start, stop and restart a container, but a restart keeps the old image:
there is no way to roll a Container Manager project onto a new image. That is what
`rebuild_docker_project` adds. It is DSM's own "Build" button (SYNO.Docker.Project
`build` with `force_pull`): pull first while the old container keeps running, then
recreate what changed. The interruption is the recreate only, not a stop/edit/start.

The image tag itself is edited in the project's compose file on the share, not here.
DSM reads that file from disk on every call (verified 2026-10-09: a line appended on
the share showed up in `get` immediately), so this server never needs to write YAML.

Two bounds; the tool stays off unless both are set:
  SYNOLOGY_ENABLE_PROJECT_REBUILD=true   the tool refuses otherwise
  SYNOLOGY_REBUILD_PROJECTS=app1,...     only these project names, exact match
The method names and parameters come from Container Manager's own webapi definition
(/var/packages/ContainerManager/target/webapi/SYNO.Docker.lib and its .so on DSM 7),
since Synology documents none of them.
"""

from __future__ import annotations

import json
from os import environ

from synology_mcp import api
from synology_mcp.app import check, fmt, mcp

_ENABLED = environ.get("SYNOLOGY_ENABLE_PROJECT_REBUILD", "").strip().lower() in ("1", "true", "yes")
_ALLOWED = {p.strip() for p in environ.get("SYNOLOGY_REBUILD_PROJECTS", "").split(",") if p.strip()}

# A pull of a large image over the NAS uplink takes minutes; the client default would
# cut the call off while DSM carries on, and the result would be unknown.
_BUILD_TIMEOUT = float(environ.get("SYNOLOGY_REBUILD_TIMEOUT", "900"))


# DSM returns the whole compose log, every layer's progress bar included: a 111 MB
# pull came back as ~180 lines. Only the status lines matter.
_PROGRESS = ("Pulling fs layer", "Waiting", "Downloading", "Verifying Checksum",
             "Download complete", "Extracting", "Pull complete", "Already exists")


def _trim_log(log: str) -> str:
    keep = [l.strip() for l in log.splitlines() if l.strip() and not any(p in l for p in _PROGRESS)]
    return "\n".join(keep)


async def _find_project(name: str) -> dict:
    data = check(await api.call("SYNO.Docker.Project", "list", version=1))
    items = data.values() if isinstance(data, dict) else data
    for p in items:
        if isinstance(p, dict) and p.get("name") == name:
            return p
    raise ValueError(f"no Container Manager project named {name!r}")


def _id(pid: str) -> str:
    """DSM JSON-decodes every parameter. A bare UUID that starts with digits and an `e`
    (`903150ef-...`) decodes as a truncated number and the project is "not found"
    (synoscgi: `project not found: '903150': 'map::at'`). Send it as a JSON string."""
    return json.dumps(pid)


def _summary(p: dict) -> dict:
    return {
        "id": p.get("id"),
        "name": p.get("name"),
        "status": p.get("status"),
        "path": p.get("path"),
        "updated_at": p.get("updated_at"),
        "containers": [
            {
                "name": c.get("Name") or c.get("name"),
                "image": (c.get("Config") or {}).get("Image") or c.get("Image") or c.get("image"),
                "started_at": (c.get("State") or {}).get("StartedAt") if isinstance(c.get("State"), dict) else None,
            }
            for c in p.get("containers", []) or []
            if isinstance(c, dict)
        ],
    }


@mcp.tool()
async def get_docker_project(name: str) -> str:
    """
    Show one Container Manager project: status, path, containers and its compose file.

    Args:
        name: Project name (from list_docker_projects)
    """
    pid = (await _find_project(name))["id"]
    p = check(await api.call("SYNO.Docker.Project", "get", version=1, id=_id(pid)))
    return fmt({**_summary(p), "content": p.get("content")})


@mcp.tool()
async def rebuild_docker_project(name: str, force_recreate: bool = False) -> str:
    """
    Pull the images of a Container Manager project and recreate what changed. [control]

    This is DSM's "Build": use it after changing an image tag in the project's compose
    file. The old container keeps running during the pull; only the recreate
    interrupts the service. Refused unless SYNOLOGY_ENABLE_PROJECT_REBUILD=true and
    the project is listed in SYNOLOGY_REBUILD_PROJECTS.

    Args:
        name: Project name (from list_docker_projects)
        force_recreate: Recreate containers even if nothing changed (default false)
    """
    if not _ENABLED:
        raise RuntimeError("Project rebuild is disabled. Set SYNOLOGY_ENABLE_PROJECT_REBUILD=true to enable it.")
    if name not in _ALLOWED:
        raise RuntimeError(f"Project {name!r} is not in SYNOLOGY_REBUILD_PROJECTS ({', '.join(sorted(_ALLOWED)) or 'empty'}).")

    before = await _find_project(name)

    # api.call() would use the client-wide timeout, too short for a pull, so the
    # request is made here with the session api.call() maintains.
    params = {
        "api": "SYNO.Docker.Project",
        "method": "build",
        "version": "1",
        "id": _id(before["id"]),
        "force_pull": "true",
        "force_recreate": "true" if force_recreate else "false",
        "_sid": await api._ensure_session(),
    }
    r = await api._get_client().get("/webapi/entry.cgi", params=params, timeout=_BUILD_TIMEOUT)
    try:
        result = r.json()
    except json.JSONDecodeError:
        result = {"success": r.status_code == 200, "raw": r.text[-2000:]}
    check(result)

    build = result.get("data", result.get("raw"))
    if isinstance(build, dict) and isinstance(build.get("log"), str):
        build = {**build, "log": _trim_log(build["log"])}
    after = check(await api.call("SYNO.Docker.Project", "get", version=1, id=_id(before["id"])))
    return fmt({"project": name, "build": build, "after": _summary(after)})
