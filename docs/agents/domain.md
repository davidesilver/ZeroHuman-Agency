# Domain Docs

How the engineering skills should consume this repo's domain documentation when exploring the codebase.

## Before exploring, read these

- **`GLOSSARY.md`** at the repo root (if present).
- **ADRs & Decisions**: read decisions that touch the area you are about to work in.
- ADRs live in docs/adr/ or docs/

If any of these files don't exist, **proceed silently**. Don't flag their absence; the `/domain-modeling` skill creates them lazily when terms or decisions get resolved.

## File structure

Single-context repo layout:

```
/
├── GLOSSARY.md
├── docs/adr/
└── src/ (or scripts/)
```

## Use the glossary's vocabulary

When your output names a domain concept (in an issue title, a refactor proposal, a hypothesis, a test name), use the established terms. Don't drift to synonyms the project avoids.
