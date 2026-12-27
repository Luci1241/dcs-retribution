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
PRs wait weeks. While making changes and before `gh pr create`, do the following.

1. **Keep the PR to one task.** Branch from an up-to-date base branch (`custom-mods` on the
   `Luci1241/dcs-retribution` fork; `dev` when targeting upstream `dcs-retribution/dcs-retribution`),
   with no unrelated commits or files. Split anything much over ~1,000 changed lines into a stack
   of PRs (unless a single work-package PR is explicitly requested).
2. **Check save compatibility** if the diff touches anything pickled (`game/` classes, unit
   variant names, enums, settings) or bumps pydcs. Add migrations as [REVIEW.md](REVIEW.md) section 1
   describes. This is the most common thing that breaks after merge.
3. **Run in-progress adversarial reviews (plural where required) while making changes.** Don't
   wait until everything is written—and don't review your own work in the same context that wrote
   it. As you complete non-trivial subsystems, logical commits, or risky changes (and again on the
   local branch diff before opening a PR), spawn a fresh-context Adversarial Reviewer subagent (or
   separate session; in Claude Code: `/code-review high`), give it the local `git diff` and
   [REVIEW.md](REVIEW.md), and tell it to find concrete inputs or save states that break the
   change. Fix confirmed findings and run another fresh pass as needed until local changes are
   clean. For a trivial data-only change (one faction, campaign or yaml entry), checking section 4
   of REVIEW.md is enough.
4. **Run the CI checks** and fix any failures: `black .`, `mypy game`, `mypy tests`,
   `pytest tests` (plus `npm run build` in `client/` if `client/src/` changed, and Lua syntax
   checks if `.lua` files changed).
5. **Write the PR description** with the sections [REVIEW.md](REVIEW.md) section 6 asks for: how it was
   tested in DCS, whether old saves load, the changelog entry, and what the in-progress AI
   reviews found and what you fixed (then append the final PR-level review outcome once the PR
   gate below completes). If you couldn't test in DCS, say so plainly. Don't imply testing that
   didn't happen.

When asked to review someone else's PR, use REVIEW.md as well and report findings with the
failing scenario, most severe first.

## Default fork PR, Adversarial Review & Staged Build Workflow (`Luci1241/dcs-retribution`)

When implementing changes on the `Luci1241/dcs-retribution` fork (`custom-mods`), do not push
directly to `custom-mods`. Follow this two-stage gated lifecycle by default for every task or work package:

1. **Verify GitHub account & branch:** Confirm `gh auth status` is active on `Luci1241` **and**
   repo-local `git config user.name` / `user.email` match `Luci1241` (never a work account), then
   branch cleanly from an up-to-date `custom-mods`.
2. **Stage 1 — In-progress adversarial reviews during implementation:** While building the change
   (per subsystem/milestone on multi-part tasks, and before pushing the PR), run one or more
   fresh-context Adversarial Reviewer subagents against your local `git diff` + [REVIEW.md](REVIEW.md).
   Fix every confirmed finding, add regression tests, and pass all CI checks, save-compatibility
   checks, and real-save smoke tests before opening the PR.
3. **Open the Pull Request:** Push the feature branch and open a Pull Request targeting
   `custom-mods` using `--repo Luci1241/dcs-retribution` (without `--repo`, `gh` defaults to the
   `upstream` remote and may fail on org OAuth restrictions). Use `--body-file` or the REST API
   on Windows so long descriptions aren't truncated.
4. **Stage 2 — Final PR-level Adversarial Review gate:**
   - Once the PR is open, spawn a brand-new, isolated Adversarial Reviewer subagent with **zero
     shared context** from either the implementation or the Stage 1 in-progress reviews. Provide
     it only the PR number / `gh pr diff <PR> --repo Luci1241/dcs-retribution`, `AGENTS.md`,
     [REVIEW.md](REVIEW.md), the task specification, and read/test repo access.
   - The reviewer must audit the complete integrated PR diff holistically—hunting for cross-file
     interactions, concrete breaking inputs, legacy `.retribution` save crashes, Lua/UI/MP
     regressions, and missing tests—and post its structured review (`VERDICT: BLOCK` or
     `VERDICT: APPROVE` with severity-ranked findings) directly onto the PR via
     `gh pr comment <PR> --repo Luci1241/dcs-retribution --body-file <file>`.
   - **Wait for the PR reviewer's verdict before merging or building.** If `VERDICT: BLOCK`
     (any `CRITICAL`, `HIGH`, or valid `MEDIUM` finding), fix the findings on the PR branch,
     add regression tests, re-run CI, push, update the PR summary with what was caught/fixed,
     and re-run a fresh PR-level Adversarial Reviewer until it posts `VERDICT: APPROVE` and
     local CI checks (plus any GitHub Actions checks if configured) are green.
5. **Merge & local staged build:** Once approved, merge the PR into `custom-mods`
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
