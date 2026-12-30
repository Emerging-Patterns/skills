# Plugins

| Plugin | Skill | Purpose |
| :--- | :--- | :--- |
| `bend-spec` | `spec-first-feature` | Add or change behavior with per-guarantee law files, quantified proofs, and a clean proof gate |
| `bend-spec` | `analyze-specify-prove` | Audit and bring an existing Bend project under per-guarantee law files and quantified proofs |
| `bend-spec` | `perf-under-proof` | Optimize proven Bend code while preserving guarantees |
| `bend-spec` | `find-packages` | Search and evaluate Bend hub packages before building |
| `bend-ecosystem` | `find-users` | Survey downstream Bend repos depending on or mentioning org packages |
| `bend-fleet` | `fleet-upgrade` | Upgrade and release the Emerging-Patterns Bend package fleet in dependency order |

## Updating a skill

Keep skills aligned with each repo's `AGENTS.md` and `LAWS.bend` / `laws/`. Re-run prompts in `evals/evals.json` after substantive edits and bump `version` in `.claude-plugin/plugin.json`.
