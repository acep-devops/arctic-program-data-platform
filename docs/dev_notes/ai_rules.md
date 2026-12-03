Professionals treat AI coding agents like fast junior engineers: **agents draft code, run checks, and open branches or draft PRs, while humans own `git push` and merges**.

### 1. Pro Rules for AI + Git

* **Human owns `git push` and merges:** Never let an agent push directly to `main` or protected branches without human review. Even when teams use automated GitHub workflows, humans stay in the approval loop before changes land.
* **Work on short feature branches:** Keep `main` clean. Have the agent edit files on a branch (like `feat/silver-airtable-sql`), inspect `git diff`, run tests, and open a small Pull Request (PR).
* **Trust ground-truth checks over agent summaries:** Agents sometimes claim a task passed when edge cases or syntax issues remain. Run deterministic checks (`pytest`, `gitleaks`, `bq --dry_run`) yourself before pushing.
* **Track provenance in commits and PRs:** Reference the prompt file, agent role, or model used in your commit message or PR notes so you can trace why code changed later.
* **Keep changes small and scoped:** Give each prompt or agent a clear boundary (for example, one SQL file or one MCP tool) instead of wide, multi-system rewrites in a single pass.
