# Awesome Data Skills

Human- and AI-readable skills for working with data, with an initial focus on online Earth science repositories.

Skills are portable instruction packages for AI agents. Each skill lives in its own directory and contains a `SKILL.md` with YAML frontmatter, plus optional `agents/`, `references/`, `scripts/`, or `assets/` resources. A skill describes the workflow an agent should follow; it does not replace the API client or MCP server that provides access to data.

## Skills

### Earth science data

- [NES-LTER Data](skills/nes-lter-data/) — Discover and query New England Shelf Long-term Ecological Research (NES-LTER) oceanographic data through the NES-LTER MCP and API. Includes CTD profiles, cruises, casts, underway data, bottles, nutrients, HPLC, chlorophyll, events, schemas, tracks, and provenance-aware reporting.

## Installing a skill

Copy the skill directory into the skills directory used by your agent, or point an agent at this repository. Skills may bundle executable clients and references; external connectors such as MCP are optional unless a skill explicitly says otherwise.

## Contributing

New skills and improvements are welcome through pull requests. Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening one.

## Design principles

- Prefer workflows that are useful to both people and AI agents.
- Keep `SKILL.md` concise; move detailed schemas and endpoint notes into `references/`.
- Start with metadata and bounded summaries before requesting large data payloads.
- Preserve provenance, units, filters, and retrieval timestamps in data products.
- Document the connector or MCP dependency without embedding credentials or private configuration.
