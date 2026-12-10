#!/usr/bin/env bash
# Bring synology-mcp in this repo to the latest upstream release, in place.
#
# The image pins rafalr100/synology-mcp to a commit; its version is `version` in
# upstream's pyproject.toml at that commit. Argus follows upstream releases, so
# the pin moves to the commit of a newer release. Called by the upstream-watch
# workflow (visibilityspots/github-workflows) from the repo root; prints the
# version. A release that adds or drops tools fails goss (`tools 73 rebuild`):
# that PR then opens as TEST FAILED and needs the count updated by hand.
#
#   .github/upstream-bump.sh             latest release
#   .github/upstream-bump.sh <sha>       a given upstream commit (workflow test runs)
#   .github/upstream-bump.sh --current   print the version in the repo, change nothing
set -euo pipefail

upstream=rafalr100/synology-mcp
gh_api() { curl -fsSL -H 'Accept: application/vnd.github+json' ${GITHUB_TOKEN:+-H "Authorization: Bearer $GITHUB_TOKEN"} "https://api.github.com/$1"; }
version_at() { curl -fsSL "https://raw.githubusercontent.com/${upstream}/$1/pyproject.toml" | sed -n 's/^version *= *"\([^"]*\)".*/\1/p' | head -n 1; }

cur_ref=$(sed -n 's/^ARG SYNOLOGY_MCP_REF=//p' Dockerfile | head -n 1)
[[ "$cur_ref" =~ ^[0-9a-f]{40}$ ]] || { echo "cannot read SYNOLOGY_MCP_REF from Dockerfile" >&2; exit 2; }
cur_version=$(version_at "$cur_ref")
[ -n "$cur_version" ] || { echo "no version in pyproject.toml at ${cur_ref}" >&2; exit 2; }
[ "${1:-}" = --current ] && { echo "$cur_version"; exit 0; }

if [ -n "${1:-}" ]; then
  ref=$1
else
  tag=$(gh_api "repos/${upstream}/releases/latest" | jq -r .tag_name)
  ref=$(gh_api "repos/${upstream}/commits/${tag}" | jq -r .sha)
fi
[[ "$ref" =~ ^[0-9a-f]{40}$ ]] || { echo "unexpected upstream commit: $ref" >&2; exit 2; }
version=$(version_at "$ref")
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "unexpected upstream version: '$version'" >&2; exit 2; }

# the pin is past the last release on purpose: only a newer version moves it
if [ -n "${1:-}" ] || { [ "$version" != "$cur_version" ] && [ "$(printf '%s\n%s\n' "$cur_version" "$version" | sort -V | tail -n 1)" = "$version" ]; }; then
  sed -i "s/^ARG SYNOLOGY_MCP_REF=.*/ARG SYNOLOGY_MCP_REF=${ref}/" Dockerfile
  grep -qx "ARG SYNOLOGY_MCP_REF=${ref}" Dockerfile || { echo "SYNOLOGY_MCP_REF not bumped" >&2; exit 3; }
else
  version=$cur_version
fi

echo "$version"
