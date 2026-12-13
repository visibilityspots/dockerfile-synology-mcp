# Changelog
All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [v0.4.0-7] - 2026-12-13
### :bug: Bug Fixes
- [`034523c`](https://github.com/visibilityspots/dockerfile-synology-mcp/commit/034523c25bfcf3b627c4007c7e74704dcd337e33) - **projects**: send the project id to DSM as a JSON string *(commit by [@visibilityspots](https://github.com/visibilityspots))*

### :construction_worker: Build System
- [`59671dd`](https://github.com/visibilityspots/dockerfile-synology-mcp/commit/59671ddcc2022c48426485eb973626786130cd7f) - open a tested PR for each new upstream version *(commit by [@visibilityspots](https://github.com/visibilityspots))*
- [`388d70d`](https://github.com/visibilityspots/dockerfile-synology-mcp/commit/388d70d3a6bb51be16771b99858282c334883cfc) - **upstream-watch**: start on Argus' new-version event, no schedule *(commit by [@visibilityspots](https://github.com/visibilityspots))*
- [`3e8c2f2`](https://github.com/visibilityspots/dockerfile-synology-mcp/commit/3e8c2f2e1e561bd24f6c6de1f399acf0aa5adcb7) - pass the version Argus saw to upstream-watch *(commit by [@visibilityspots](https://github.com/visibilityspots))*


## [v0.4.0-6] - 2026-12-02
### :bug: Bug Fixes
- [`3e60d82`](https://github.com/visibilityspots/dockerfile-synology-mcp/commit/3e60d8224be84880526e7b29226b6708d6e8d6bc) - remove pip from the runtime image *(commit by [@visibilityspots](https://github.com/visibilityspots))*


## [v0.4.0-5] - 2026-12-02
### :sparkles: New Features
- [`2b404d9`](https://github.com/visibilityspots/dockerfile-synology-mcp/commit/2b404d9928a97a3ffac492ec6f388e9805d6e1f4) - synology-mcp image over streamable HTTP with project rebuild *(commit by [@visibilityspots](https://github.com/visibilityspots))*

[v0.4.0-5]: https://github.com/visibilityspots/dockerfile-synology-mcp/compare/f98a0d19765dde3a843018d58ca4d222c2c6c9cb...v0.4.0-5
[v0.4.0-6]: https://github.com/visibilityspots/dockerfile-synology-mcp/compare/v0.4.0-5...v0.4.0-6
[v0.4.0-7]: https://github.com/visibilityspots/dockerfile-synology-mcp/compare/v0.4.0-6...v0.4.0-7
