# Issue tracker: GitHub

Issues and specs for this repo live as GitHub issues on `davidesilver/ZeroHuman-Agency`. Use the `gh` CLI for all operations.

## Conventions

- **Create an issue**: `gh issue create --repo davidesilver/ZeroHuman-Agency --title "..." --body "..."`. Use a heredoc for multi-line bodies.
- **Read an issue**: `gh issue view <number> --repo davidesilver/ZeroHuman-Agency --json number,title,body,labels,comments`.
- **List issues**: `gh issue list --repo davidesilver/ZeroHuman-Agency --state open --json number,title,body,labels,comments`.
- **Comment on an issue**: `gh issue comment <number> --repo davidesilver/ZeroHuman-Agency --body "..."`.
- **Apply / remove labels**: `gh issue edit <number> --repo davidesilver/ZeroHuman-Agency --add-label "..."` / `--remove-label "..."`.
- **Close**: `gh issue close <number> --repo davidesilver/ZeroHuman-Agency --comment "..."`.

## Pull requests as a triage surface

**PRs as a request surface: no.**

## When a skill says "publish to the issue tracker"

Create a GitHub issue via `gh issue create --repo davidesilver/ZeroHuman-Agency`.

## When a skill says "fetch the relevant ticket"

Read it via `gh issue view <number> --repo davidesilver/ZeroHuman-Agency`.

## Wayfinding operations

Used by `/wayfinder`. The **map** is a single issue with **child** issues as tickets.

- **Map**: a single issue labelled `wayfinder:map`, holding Notes / Decisions-so-far / Fog body: `gh issue create --repo davidesilver/ZeroHuman-Agency --label wayfinder:map`.
- **Child ticket**: an issue linked to the map with `Part of #<map>` at the top of the body. Labels: `wayfinder:<type>` (`research`/`prototype`/`grilling`/`task`). Once claimed, assigned to the driving dev.
- **Blocking**: record `Blocked by: #<n>` in the issue body. A ticket is unblocked when every blocker is closed.
- **Claim**: `gh issue edit <n> --repo davidesilver/ZeroHuman-Agency --add-assignee @me`.
- **Resolve**: post resolution with `gh issue comment <n> --repo davidesilver/ZeroHuman-Agency --body "<answer>"`, then close `gh issue close <n> --repo davidesilver/ZeroHuman-Agency`, and update the map.
