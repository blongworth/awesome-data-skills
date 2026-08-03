# Contributing a skill

This repository is a curated collection of reusable data skills. Submit each skill as a focused pull request so reviewers can validate its workflow and its data-source assumptions.

## Skill layout

Create a lowercase, hyphenated directory under `skills/`:

```text
skills/<skill-name>/
├── SKILL.md
├── agents/openai.yaml       # recommended UI metadata
├── references/               # optional, load-on-demand documentation
├── scripts/                  # optional deterministic helpers
└── assets/                  # optional output assets
```

Every `SKILL.md` must have YAML frontmatter containing `name` and `description`. The description should say what the skill does and when an agent should use it. Keep the body below 500 lines and write concrete, tool-aware instructions.

Do not add README, installation-guide, changelog, or other process documents inside an individual skill. Put repository-level explanations here and in the root README.

## Data-source requirements

For skills that access an online repository:

1. Identify the authoritative API, archive, or connector and link to it.
2. Explain setup and required MCP/tool dependency without including secrets.
3. Describe discovery before retrieval, pagination or size limits, and common failure modes.
4. Require source URLs, retrieval time, filters, and units in reported results when available.
5. Prefer read-only operations unless the source explicitly supports safe writes.
6. State how the skill was tested, including a small representative query when possible.

## Review checklist

- `SKILL.md` frontmatter and directory name are valid.
- The skill is specific enough to trigger for the intended tasks and does not over-trigger.
- Instructions distinguish MCP access from the workflow the skill provides.
- Examples use bounded results and avoid fabricated values.
- References are linked directly from `SKILL.md` and are not duplicated unnecessarily.
- Run the skill validator before submitting:

```bash
python3 /Users/brett/.codex/skills/.system/skill-creator/scripts/quick_validate.py skills/<skill-name>
```
