# Agent guide for DCS Retribution

Instructions for AI coding agents (Claude Code, Copilot, Cursor, Codex, Antigravity, ...) working in this repo.

## Maintainer workflows

Step-by-step workflows live in `.claude/skills/<name>/SKILL.md` (Agent Skills format). Any
agent can follow them: read the `SKILL.md`, then any files it links to. Helper scripts are
stdlib-only Python.

| Workflow | When | File |
|---|---|---|
| Update pydcs to a new DCS version | New DCS patch; "update/bump pydcs" | [.claude/skills/update-pydcs/SKILL.md](.claude/skills/update-pydcs/SKILL.md) |
| Add or update a mod | New mod, new mod version, mod units moved to base game | [.claude/skills/mod-support/SKILL.md](.claude/skills/mod-support/SKILL.md) |

Planned: terrain/beacon updates (wiki *New-terrain-module-checklist*).

## Before you commit or open a PR

Maintainer review time is the bottleneck in this repo: one maintainer does most reviews, and
PRs wait weeks. Before a commit or `gh pr create`, do the following.

1. **Run the CI checks** and fix any failures: `black .`, `mypy game`, `mypy tests`,
   `pytest tests` (plus `npm run build` in `client/` if `client/src/` changed, and Lua syntax
   checks if `.lua` files changed).
2. **Check save compatibility** if the diff touches anything pickled (`game/` classes, unit
   variant names, enums, settings) or bumps pydcs. Add migrations as [REVIEW.md](REVIEW.md) section 1
   describes. This is the most common thing that breaks after merge.
3. **Keep the PR to one task.** Branch from an up-to-date base branch (`custom-mods` on the
   `Luci1241/dcs-retribution` fork; `dev` when targeting upstream `dcs-retribution/dcs-retribution`),
   with no unrelated commits or files. Split anything much over ~1,000 changed lines into a stack of PRs.
4. **Write the PR description** with the sections [REVIEW.md](REVIEW.md) section 6 asks for: how it was
   tested in DCS, whether old saves load, the changelog entry, and what the AI review found
   and what you fixed (add/update the AI review section after Step 5 completes). If you couldn't
   test in DCS, say so plainly. Don't imply testing that didn't happen.
5. **Run an adversarial review in a fresh context.** Don't review your own work in the same
   context that wrote it. Start a subagent or separate session (in Claude Code:
   `/code-review high`), give it the diff and [REVIEW.md](REVIEW.md), and tell it to find
   the concrete inputs or save states that break the change. Fix the confirmed findings and
   review again until none remain. For a trivial data-only change (one faction, campaign or
   yaml entry), checking section 4 of REVIEW.md is enough.

When asked to review someone else's PR, use REVIEW.md as well and report findings with the
failing scenario, most severe first.

## Default fork PR, Adversarial Review & Staged Build Workflow (`Luci1241/dcs-retribution`)

When implementing changes on the `Luci1241/dcs-retribution` fork (`custom-mods`), do not push
directly to `custom-mods`. Follow this gated PR lifecycle by default for every task or work package:

1. **Verify GitHub account & branch:** Confirm `gh auth status` is active on `Luci1241` **and**
   repo-local `git config user.name` / `user.email` match `Luci1241` (never a work account), then
   branch cleanly from an up-to-date `custom-mods`.
2. **Pre-PR verification & open PR:** After passing all CI checks, save-compatibility checks,
   and real-save smoke tests above, push the feature branch and open a Pull Request targeting
   `custom-mods` using `--repo Luci1241/dcs-retribution` (without `--repo`, `gh` defaults to the
   `upstream` remote and may fail on org OAuth restrictions). Use `--body-file` or the REST API
   on Windows so long descriptions aren't truncated.
3. **Spawn a fresh-context Adversarial Reviewer subagent (Pass 1..N):**
   - Spawn an isolated subagent with **zero shared implementation context**. Provide it only
     the PR number / `gh pr diff <PR> --repo Luci1241/dcs-retribution`, `AGENTS.md`,
     [REVIEW.md](REVIEW.md), the task specification, and read/test repo access.
   - The reviewer must actively hunt for concrete breaking inputs, legacy `.retribution` save
     crashes, Lua/UI/MP regressions, and missing tests, and post its structured review
     (`VERDICT: BLOCK` or `VERDICT: APPROVE` with severity-ranked findings) directly onto the
     PR via `gh pr comment <PR> --repo Luci1241/dcs-retribution --body-file <file>`.
   - **Wait for the subagent's verdict before merging or building.** If `VERDICT: BLOCK`
     (any `CRITICAL`, `HIGH`, or valid `MEDIUM` finding), fix the findings on the PR branch,
     add regression tests, re-run CI, push, update the PR summary with what was caught/fixed,
     and run a fresh Adversarial Reviewer pass (`Pass 2`, `Pass 3`, ...) until a pass posts
     `VERDICT: APPROVE` and local CI checks (plus any GitHub Actions checks if configured) are
     green.
4. **Merge & local staged build:** Once approved, merge the PR into `custom-mods`
   (`gh pr merge <PR> --repo Luci1241/dcs-retribution --merge --delete-branch`), pull clean
   `custom-mods`, and — for code, resource, or UI changes (skip for docs-only PRs) — build the
   staged PyInstaller bundle into `dist/dcs-retribution/`. Do **not** deploy over the live DCS
   Retribution installation unless the user explicitly asks to deploy live.

## Repo basics

- Base branch: `custom-mods` on the `Luci1241/dcs-retribution` fork (`dev` on upstream
  `dcs-retribution/dcs-retribution`). Python venv in `venv/` (`venv/Scripts/python.exe` on Windows).
- pydcs comes from https://github.com/dcs-retribution/pydcs (branch `retribution`), pinned by
  commit in `requirements.txt`. Mod units live in `pydcs_extensions/`, never in pydcs.
- Checks CI runs: `black --check .`, `mypy game`, `mypy tests`, `pytest tests`.
- User-facing changes get a line in `changelog.md` under the top version.
- Wiki (maintainer docs): https://github.com/dcs-retribution/dcs-retribution/wiki
