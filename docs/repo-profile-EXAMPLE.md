# Repo profile — EXAMPLE (`AXCMED/Plantoes-app`)

> **This is a worked example, not a template to ship as-is.** It is the live profile of the
> repository ADW was built in: a full-stack TypeScript monorepo (React 19 + Vite, Hono + PostgreSQL
> 16 + Drizzle, one shared npm workspace). Cut it into the folder layout with
> `python3 <plugin>/scripts/adw_profile.py split --from docs/repo-profile-EXAMPLE.md --to <your repo root>`
> (`.claude/adw/profile/{shared,build,review}.md`, plus §16 and §17 as `.claude/rules/adw-rules-*.md`; adw-core §9
> has the table), then replace **every** value. Keep the section numbers: the contract cites them as `repo-profile §N`
> and the anchors §1–§18 are frozen. §19 to §25 are optional; §20 to §25 are sketched at the end.

Every repo-specific value the shared agent contract needs. One of these lives in each repo that
runs `/adw:init`, `/adw:build`, `/adw:pr-ready` or `/adw:code-review`; the contract files themselves
(`adw-core.md`, `adw-init.md`, `adw-build.md` and its `adw-build-*.md` parts, `pr-ready.md`, `review-core.md`,
`code-review.md`, `cleanup.md`, `adw-dispatch.md`) ship in the `adw` plugin and are
never copied into a repo.

The format is prose and tables, not a parsed config. The reader is an agent, so precision matters
more than syntax.

**Section anchors are frozen** — the contract files cite `repo-profile §1`…`§18` by number, and the
optional §19 to §25 where a profile carries them. Do not renumber. Add new sections at the end.

| § | Section | Read by |
|---|---|---|
| §1 | Identity and layout | orientation |
| §2 | Paths | adw-core §1, adw-init Phase 4, adw-build §3.5, pr-ready §2/§5 |
| §3 | Branches | adw-core §2/§6, adw-build Phase 0, adw-build §3.7 (merge gate), adw-init triage item 9 |
| §4 | Worktree provisioning | adw-build Phase 2, review-core §1.2, pr-ready §4.3 |
| §5 | Gates (and an optional gate script) | adw-build §3.2, review-core §4, pr-ready §4.3, adw-core §8 |
| §6 | Layer map — which gates a diff obligates | review-core §4, adw-build §3.2 |
| §7 | Gate files — the tripwire list | pr-ready §4.2 |
| §8 | Blast-radius paths | review-core §7 |
| §9 | CI coverage | pr-ready §"When to reach for this" |
| §10 | Environment faults | adw-build §3.3 |
| §11 | Trap domains | adw-core §3, adw-build §3.1 |
| §12 | Running a single test | adw-core §2, adw-build §3.2 |
| §13 | Review layers and their standards docs | code-review Phase 2 |
| §14 | Risk scoring | code-review Phase 3 |
| §15 | Review emphasis + Blocking severity classes (and an optional lane tier) | code-review Phase 4, review-core §9, adw-core §8, adw-build §3.7 |
| §16 | Project rule tables | code-review Phase 5.2, 5.3 |
| §17 | Convention doc routing | code-review Phase 6.2 |
| §18 | Disposable state | cleanup Phase 3, 5; adw-build Phase 5 (`Provisioned files`) |
| §19 | Review-lane map, layer to angle (optional; absent → derived) | code-review lane table |
| §20 | Visual port loop (optional; absent → no `shape: port`) | adw-core §2/§3/§7, adw-init Phase 1/2/3/4, adw-build Phase 0/§3.1/§3.2/§3.3/§3.4/§3.6 |
| §21 | App smoke (optional; absent → no smoke) | adw-build §3.5/§3.7/§3.8, adw-core §7 |
| §22 | Card tracker status names (optional; absent → status is never moved) | adw-core §2/§10, adw-init Phase 0.5, adw-build Phase 0/5 |
| §23 | Visual verify (optional; absent → no render compare and no design sign-off) | adw-build Phase 0/1/§3.2a/§3.4/§3.5/§3.6/§3.7/Phase 4/Phase 5, adw-core §6/§7, adw-init Phase 3/4 |
| §24 | Registry files (optional; absent → every shared file is shared code) | adw-core §1.1/§4/§4.1, adw-init Phase 1, adw-build Phase 1/§3.1/§3.7/Phase 4 |
| §25 | Own review (optional; absent → `/adw:code-review`) | pr-ready §2, adw-build §3.6 |

---

## §1 — Identity and layout

Medical shift-management PWA. React 19 + Vite + TypeScript frontend, Hono.js + PostgreSQL 16 +
Drizzle API, one npm workspace shared package. npm workspaces monorepo.

| Root | What |
|---|---|
| `src/` | frontend |
| `api/` | Hono REST API (its own `package.json`, `tsconfig.json`, vitest configs) |
| `packages/shared/` | `@plantoes/shared` — Zod schemas both sides import; a `composite` TS project whose `dist/` is gitignored |
| `tests/` | Playwright e2e |
| `scripts/` | repo tooling |

`CLAUDE.md` is the human-facing companion to this file; where the two disagree, `CLAUDE.md` wins on
conventions and this file wins on commands.

## §2 — Paths

| Role | Value |
|---|---|
| **specs dir** | `docs/adw/specs/` |
| **plans dir** | `docs/adw/plans/` |
| **legacy specs dir** (read-only — adw-core §1) | `docs/superpowers/specs/` |
| **legacy plans dir** (read-only — adw-core §1) | `docs/superpowers/plans/` |
| **artifact exclusion pathspec** | `':!docs/adw/**' ':!docs/superpowers/**'` — excludes specs+plans from a code diff |
| **ADW design doc** | `<plugin>/docs/00-design.md` — ships with the plugin; cited as `design §N` |
| **source roots** (a path under one of these is production code) | `src/` `api/` `packages/` `scripts/` `tests/` |
| **subproject roots** (a spec may cite a path relative to one of these) | `api/` `functions/` `packages/shared/` |
| **code extensions** | `.ts` `.tsx` `.sql` `.css` `.json` |
| **non-code paths** (a commit confined to these is not production code) | `*.md` `docs/` `.claude/` `.agent/` |
| **standards docs** — a `<file> §N` citation must resolve to a real heading | `CLAUDE.md` (Gold Standard rules at `###`) · `api/CONVENTIONS.md` (`##`) · `docs/ui_standards.md` (`##`) · `docs/backend_standards.md` (`##`) · `docs/analytics_standards.md` (`##`) |
| **comment rule** | `CLAUDE.md` §4 — one terse line + a spec ref; never a multi-line rationale comment |
| **learning docs** | `.agent/lessons.md` (code patterns) · `.agent/review-calibration.md` (review judgment) |

**The legacy root.** `docs/superpowers/` was ADW's artifact root until 2026-09-09. It was the
wrong home twice over: it names a plugin ADW merely calls rather than the system that owns the
files, and its `specs/` mixes ADW output with pre-ADW hand-authored design docs and with the
hand-authored umbrellas (`billing/`, `prototype-port/`, `landing-port/`, …) that stay there.
**Nothing was migrated** — 757 tracked files, cross-referenced from 309 others and from merged PR
bodies. The root is frozen, not forbidden (adw-core §1): nothing already in it is rewritten, no
new intent is born there, and an intent that already lives there keeps writing its later units
there. Reads check both roots, `docs/adw/specs/` first.

`docs/ui_standards.md` skips §9 and numbers two sections `## 10.`, so a `§10` citation there is
ambiguous — report every match, never just the first.

Gitignored build output a path check must skip: `packages/shared/dist` and friends — resolve with
`git check-ignore -q` rather than a hardcoded list.

## §3 — Branches

| Role | Value |
|---|---|
| **default base** | `develop` |
| **production branch** | `main` |
| **long-lived integration branches** | `feat/**` |
| **merge convention** | squash |
| **auto-merge default** | `on` |
| **merge-protected paths** | `.claude/**` `.github/workflows/**` `firebase.json` `.firebaserc` `api/drizzle.config.ts` `api/src/db/**` `api/drizzle/**` |
| **UI paths** | `src/**` `packages/shared/**` `index.html` `public/**` |
| **test sources** | `**/*.test.ts` `**/*.test.tsx` `**/__tests__/**` |

`develop` is never merged into anything, so "the base branch is still unmerged" never expires for it
(adw-core §1.1 liveness).

The last four rows are read by `adw-build §3.7`'s merge gate, at merge time, so each cell holds the
value alone: no note in the cell. **auto-merge default** is `on` or `off`; `off` is the kill switch
and also stops runs already in flight, and a profile with no row reads as `off`. **merge-protected
paths**: a PR whose diff touches one never merges without the owner; with no row, no PR auto-merges.
The gate reads these rows, and the `money` row, from the base's copy of the profile too, and the
stricter wins. **UI paths**: a `Smoke: none`
PR whose diff touches one waits for the owner; with no row, every `Smoke: none` PR waits. **test
sources**: files that never ship (test files, test source sets). A money word on an added line of one
does not hold the PR, so an assertion such as `expect(x).toBe(formatMoney(100))` is no money change.
Only that: a test source is still checked against the other rows, and the money row still matches its
path. Both copies of the profile must name the file; with no row, every money line holds. Name test
code only: a glob that also matches shipped code lets that code's money lines through. A Kotlin
repo names its source sets (`composeApp/src/*Test/**`), not a filename suffix. The three path rows
hold globs in backticks, space-separated: a double star crosses `/`, a single star does not.

## §4 — Worktree provisioning — before any gate

```bash
bash "$MAIN/scripts/link-worktree-deps.sh" "$WT"   # ALWAYS the script, ALWAYS run from $MAIN
( cd "$WT" && npm run pack:shared )                # else TS6305 (missing shared build info)
```

**Never** `ln -s "$MAIN/node_modules" "$WT/node_modules"`, and never repoint
`node_modules/@plantoes/shared` at a worktree to clear a `TS2305`/`TS6305`. `packages/shared` is an
npm workspace: the single-link shape resolves it to *main's* copy, and the intuitive fix writes
**through** the symlink into main's `node_modules`. Green in the worktree, silent corruption in a
directory nobody looks at. CLAUDE.md §8.

**Why `pack:shared` is mandatory even when the diff never touches `packages/shared`.** It is a
`composite` TS project listed under the root tsconfig's `references` and its `dist/` is gitignored,
so a fresh `git worktree add` has none. `tsc --noEmit` then fails **TS6305** on every file importing
`@plantoes/shared`. Symlinking `node_modules` does not fix it — `paths`/`references` resolve to the
*worktree's* `packages/shared`. Verified: fresh worktree → ~100 TS6305 errors; after this step → 0.

`link-worktree-deps.sh` also links the `.env` files, re-pointed at **staging** — `rm .env`
afterwards if the worktree will build a production bundle.

**Run the provisioning script from `$MAIN`, never from `$WT`.** `$MAIN` sits on the base branch, so a
PR rewriting provisioning never provisions the checkout that grades it. That pin is what keeps
`scripts/link-worktree-deps.sh` off §7's tripwire list; break it and the script belongs on that list.

### Conditional provisioning — run when the diff triggers it, before any gate

Setup, not fix cycles. Both faults wear a test-failure disguise.

- **Diff adds an npm dependency** → `npm install <dep>` from **`$WT`'s root**, never from `$WT/api`
  (that wipes the hoisted root tree). Skipped, the new import fails **TS2307** and reads as if the PR
  were broken (PR #743, `dompurify`). A later re-run of `link-worktree-deps.sh` leaves that install
  alone — it skips any entry that is already a real directory.
- **Diff touches `packages/shared/`** → nothing beyond the `pack:shared` above. Do **not** repoint
  `@plantoes/shared`: the script already points both trees' copies at `$WT/packages/shared`.

## §5 — Gates, cheapest first

Run in the worktree. `<BASE>` is the caller's diff anchor.

| # | Command | Runs when | Notes |
|---|---|---|---|
| 1 | `npx tsc --noEmit` | frontend layer | |
| 2 | `npm run lint` | frontend layer | A live test stack writes `.cache/vite-s<slot>/`, which eslint then lints and reports as ~44 phantom errors. Delete the cache; never edit `eslint.config.js`. |
| 3 | `CI=1 npm test` | frontend layer | **Never** `npx vitest run` — the root script is `cross-env TZ=America/Sao_Paulo vitest` with no `run`, so bypassing it drops the TZ pin on a repo with four documented UTC-3 date-boundary regressions. `CI=1` forces run mode; a bare `npm test` enters watch and hangs. Gate on the reported **file count**: the runner can skip whole files and still print all-passed. |
| 4 | `npm run build` | frontend layer | Catches Vite/Rollup errors `tsc` cannot see. |
| 5 | `( cd "$WT/api" && npx tsc --noEmit )` | api layer | `api/tsconfig.json` **excludes test files**, so fixture type drift is invisible to this gate. |
| 6 | `( cd "$WT/api" && npm test )` | api layer | The DB is fully mocked (`vi.mock('../../lib/db.js')` per file). Anything asserting what was *persisted* does not belong in this suite. |
| 7 | `( cd "$WT/api" && npm run test:integration )` | persistence diffs | Real Postgres. Needs `cd api && npm run db:up`. From a linked worktree this targets its own `plantaopro_test_<dir>` database. |
| 8 | `npx playwright test` | UI-touching units only | Narrow the spec selection; never drop the gate. |
| 9 | audit — see below | any code layer | |

**Gate commands with `cd` run as subshells** against the worktree path — never a bare persistent `cd`.

### Slow gates — the `[slow]` marker

Start a gate's Notes cell with `[slow]` to mark it slow. The `/adw:build` implementer and
`/adw:code-review apply` do not run a marked gate. The independent pass (`/adw:pr-ready` §4) runs it on
every pass, and so does every other gate runner (`review-core.md` §4). Mark a gate only
when both hold:

- its usual run takes several minutes, measured from your runs, not guessed;
- a unit's `verify` command lets an implementer iterate without it.

No gate in this example carries the marker: none runs several minutes per pass here.

### Gate script (optional)

A profile may name one script that runs the gates above. It takes the worktree, `<BASE>` and the
names of the gates to run (the `#` of each row). It runs each one's command in the worktree, in
table order, and prints one row per gate, `<gate> <exit code>`, then the output tail of each red
gate. It exits non-zero when any gate is red. Every gate runner then calls it in place of the
commands (`review-core.md` §4, adw-core §8). This example names none.

### The audit gate

Two invocations, one script, and the argument depends on who is calling:

| Caller | Invocation |
|---|---|
| `/adw:build`; `/adw:code-review` Phase 5.1; `/adw:pr-ready` §4.3 (committed work at a head) | `( cd "$WT" && bash scripts/audit.sh --diff <BASE> )` — `<BASE>` is always the PR's merge target, never a `since:` SHA |
| `/adw:code-review` remediation verify (fixes not yet committed) | stage the touched files, then `( cd "$WT" && bash scripts/audit.sh )` — staged mode |

`audit.sh` audits the **current directory**, not its own location. Invoking it by path
(`bash "$WT/scripts/audit.sh"`) from elsewhere runs the PR's copy against the *calling* tree: no
error, a healthy non-zero run count, a confident green over the wrong file set. Always the subshell.
Never `--all` in a review: it is slow, and a diff-scoped check has no "added lines" to grade in it.
Staged mode audits only `git diff --cached`, so stage the remediation before running it.

**Empty-scope rule (`--diff` only).** When `git diff --name-only <BASE>...HEAD` contains no
`.ts`/`.tsx`/`.sql` file matching `AUDITED_PATHS` — `^(src/|api/src/|api/drizzle/migrations/|packages/)`,
grep the variable in `scripts/audit.sh`, line numbers rot — append `--allow-empty`. Otherwise a
zero-check run must fail. Path match alone is not enough: a CSS-only diff under `src/` audits zero
files. `audit.sh --diff` compares a **commit range**, so it is blind to uncommitted work — read the
`Scope: N` line.

### The `verify:` command allowlist

A spec's `verify:` first token must be one of: `cd` `npx` `npm` `CI=1` `bash` `grep` `git` `node`.
Any other tool wraps in `bash -c '…'`.

## §6 — Layer map — which gates a diff obligates

Computed from `git diff --name-only <BASE>...HEAD`, **never judged**. A gate the diff reaches is not
optional because it looks unrelated to the change.

| Diff contains | Gates |
|---|---|
| `src/` | §5 gates 1–4 |
| `api/` | §5 gates 5–6 |
| `packages/shared/` | `npm run pack:shared` **then** both frontend and api `tsc` (both consume the built artifact) |
| a migration (`api/drizzle/`, `api/src/db/schema/`) | **static** idempotency + `_journal.json` check — the blocking gate. The runtime `( cd "$WT/api" && npx tsx --env-file=.env src/db/migrate.ts )` is opt-in, only when `$WT/api/.env` exists, because it mutates the dev DB. |
| anything that persists or reads state | §5 gate 7 (`test:integration`) — `CLAUDE.md` §5 obligates it for state-transition diffs |
| `.github/workflows/` | **static parse, per changed file**: `python3 -c "import sys,yaml;print(sorted(yaml.safe_load(open(sys.argv[1]))['jobs']))" <file>` — must exit 0 and list the jobs. This is the layer's ONLY gate: no compiler, linter or audit reads these files, and a plain scalar that truncates on a ` #` stays green everywhere until a release runs. **Never report this layer as `N/A — docs-only`.** |
| any of `src/` `api/` `packages/` | the §5 audit gate — always, covers both layers |
| docs / `.claude` / `.agent` only, and no `.github/workflows/` | skip all code gates; say so explicitly: `verification: N/A — docs-only, no code gates apply` |

**Frontend gates always run for a `src/` diff; the api gates cannot be reached by a `src/`-only diff.**
For `/adw:build`, gates 5–7 run when the diff touches `api/`, `packages/`, or a §7 gate file.

**Browser smoke (UI changes only):** click through the affected flow if you can. In this environment
the reviewer typically has no browser, so a **declared** skip is the norm, not a failure — it blocks
auto-merge (routes visual QA to the human), never apply/verify/stage. An **undeclared** skip is a stop.

## §7 — Gate files — the tripwire list

Every file a §5 gate command reads. A PR that edits one of these cannot earn a green under them
(pr-ready §4.2). Extend it together with §5 and §6, or the hole reopens.

```
package.json  api/package.json  packages/shared/package.json
scripts/audit.sh  scripts/version.ts  scripts/run-e2e-parallel.sh
vite.config.ts  api/vitest.config.ts  vitest.setup.ts
api/vitest.integration.config.ts  api/src/test/integration-setup.ts  api/.env.test
eslint.config.js
tsconfig.json  tsconfig.node.json  api/tsconfig.json  packages/shared/tsconfig.json
playwright.config.ts  tests/fixtures/auth.setup.ts  tests/fixtures/global-teardown.ts
```

`package.json` is the easiest miss: there is no root `vitest.config.ts` — the frontend test gate **is**
the `test` script line (`cross-env TZ=America/Sao_Paulo vitest`).

**Never enter a directory — name the files.** A directory entry blocks every PR that adds an
unrelated file under it, and `blocked` is unappealable, so the cost lands on PRs the rule was never
aimed at. `scripts/` sat here whole and blocked PR #922 for adding `scripts/link-worktree-deps.sh`,
which no gate command runs. Of the files under `scripts/`, these three are gate files — **no tally
here on purpose**: a count is drift surface no gate checks, and the list is what is load-bearing.

- `scripts/audit.sh` — §5 runs it from inside `$WT`, so it is the PR's own copy grading itself.
- `scripts/version.ts` — the non-obvious one: `vite.config.ts` imports `resolveVersion` /
  `resolveCommitSha` from it, so `npm run build` reads it. The blanket `scripts/` covered this by
  accident; narrowing without walking the imports would have dropped it.
- `scripts/run-e2e-parallel.sh` — the body of `test:e2e:suite`.

Everything else under `scripts/` is read by no gate command. A test file is a gate's **subject**,
never its harness; otherwise every `src/**` test would belong here too. A file added to `scripts/`
later is excluded by default and only earns a place by being read by a gate command.

**A config's setup/teardown target is itself a gate file** — the config merely names it, the target is
what runs. Listing the config and omitting its target is the subtlest form of the hole:
`vitest.setup.ts` was here from the start while its api-integration twin,
`api/src/test/integration-setup.ts`, was not. PR #894 rewrote exactly that file and matched no entry;
it tripped only because it also touched `vite.config.ts`.

**Resolve the target, do not grep for `setupFiles`.** The key is named differently per runner and
sometimes not named at all — four distinct forms appear in this list: `setupFiles`
(`vite.config.ts` → `vitest.setup.ts`; `api/vitest.integration.config.ts` →
`api/src/test/integration-setup.ts`), `globalTeardown` (`playwright.config.ts` →
`tests/fixtures/global-teardown.ts`), a **project** dependency (`playwright.config.ts`'s `setup`
project, `testMatch: /auth\.setup\.ts/`, named in `chromium`'s `dependencies` →
`tests/fixtures/auth.setup.ts`), and TS project `references` (`tsconfig.json` →
`packages/shared/tsconfig.json`). A **script body** counts too: `pack:shared` is
`npm run build -w packages/shared`, so `packages/shared/package.json`'s own `build` is what compiles
the artifact every `tsc` gate consumes. Open each config you add and follow every path it points at.

The closure is **finite and was walked** on 2026-08-07 — `packages/shared/tsconfig.json` declares no
further `references`, no listed tsconfig uses `extends`, and `packages/shared/package.json`'s `build`
is a leaf. Re-walk it when you add a config, not on a schedule.

`scripts/link-worktree-deps.sh` is deliberately **off** this list: §4 pins provisioning to `$MAIN`,
so a PR's own copy never provisions the checkout that grades it. The pin and the omission move
together.

## §8 — Blast-radius paths

When applied remediation touched any of these, fall back to comment-only — do not push or merge —
and document the stop reason (review-core §7).

- `api/src/db/schema/`, `api/migrations/`, `api/drizzle/` — DB rollout coordination.
- `packages/shared/` — front + back consume; needs `npm run pack:shared` + version bump.
- `api/src/middleware/` — auth / security.
- Root configs — `package.json`, `tsconfig*.json`, `vite.config*`, `drizzle.config*`.
- `.claude/commands/*.md`, `.claude/skills/**`, `.claude/*.md`, `.claude/adw/profile/**`,
  `.claude/rules/adw-rules-*.md` — every future agent run. The profile entries are what cover the profile files, the
  per-repo gate and environment-fault contract read at runtime — same blast radius as a command file.
- `.github/workflows/**` — ships to an environment. No gate reads these files, and the two failure
  modes are releasing broken code and stopping every release, both landing after review is over.
- Any standards doc named in §2.
- `.agent/lessons.md` — a learning doc; edits are surfaced for sign-off, never auto-landed.
- `.agent/review-calibration.md` — the append is drafting only; never pushed as part of remediation.

## §9 — CI coverage

`.github/workflows/ci.yml`. **If this section ever stops matching that file, the file wins** —
re-read it rather than trusting this list.

**`ci` is opt-in.** The `validate` job is gated on the PR carrying the `ci` label (Actions minutes are
reserved for `deploy-hosting`), so the default is that nothing ran and `gh pr checks` reports **no
checks: absent, not red**. Add the label with `gh pr edit <N> --add-label ci` for a hosted run.

On a labelled PR the job runs on a clean runner at the pushed SHA: the worktree-hook tests, `lint`,
`npm test`, `build`, api `tsc`, api `npm test` — every §6-obligated gate for a full code diff except
the audit.

| | in `ci.yml`? |
|---|---|
| **any PR without the `ci` label** | **no** — opt-in. This is the DEFAULT; assume no CI until you have checked |
| the migration-order job | **yes, mandatory** — it carries no label gate |
| `scripts/audit.sh` | **no** — in no workflow. The one §6-obligated gate CI never runs |
| api `test:integration` | **no** — needs Postgres; `ci.yml` says so in a comment |
| review posted after the last code commit | no |
| verified-SHA == merged-tree | no |
| **any PR whose base is not `main`/`develop`/`feat/**`** | **no** — `branches: [main, develop, 'feat/**']` |
| draft PRs | no — the job is gated on `draft == false` |
| a PR whose whole diff is `**/*.md`, `docs/**` or `.agent/**` | no — `paths-ignore` filters the event before the job's `if` |

**`/adw:code-review` posts an issue comment (`### Code review …`), never a GitHub review object**, so
`gh pr view --json reviews` reports `0` on every pipeline PR. The comment is the signal; keying on
`reviews` scores every PR unreviewed.

**A red status check is a note, not a gate — but never a silent one.** This repo's GitHub Actions
were billing-blocked from ~2026-07-13, and those runs fail in seconds with an empty `steps` array.
Confirm which it is — `gh run view <id> --json jobs` shows the empty-`steps` shape; `gh pr checks`
returns only the rollup and cannot tell you. Once billing is restored this paragraph must not license
attributing genuine red CI to it.

## §10 — Environment faults — abort, never consume a cycle

- Connection-refused on `test:integration` → Postgres is down. `cd api && npm run db:up`. **Never
  from a worktree agent** — it recreates the shared container and kills every concurrent run.
- `test:integration` hanging to the 600s timeout with empty output is Docker being down, not a slow
  gate.
- Disjoint failure sets plus hook timeouts across runs is Postgres memory pressure. Restart the
  container; do not start a fix cycle.
- Missing `api/.env` in the worktree → provisioning did not complete.
- A cross-worktree `.vite` / vitest cache flake. Worktrees symlink main's `node_modules`, so those
  caches are shared even though the test DBs are not.
- `TS2307` / `TS2305` / `TS6305` — §4's provisioning did not run, or ran wrong. Never the PR's defect.

### Parallel-gate isolation

`test:integration` from a **linked worktree** derives its own database (`plantaopro_test_<dir>`)
automatically — `integration-setup.ts` detects the worktree and publishes the URL the app pool reads,
so a bare declared `verify:` is already isolated and needs no env prefix. That closes both
cross-worktree deadlocks (40P01: one run's `afterEach` `TRUNCATE` vs the other's inserts) and schema
contamination (the shared DB accumulates the union of every branch's migrations and no migration can
undo it). `/adw:cleanup` drops stray `plantaopro_test_*`; `PLANTAOPRO_TEST_DB_SHARED=1` opts back into
the shared DB and must not be used inside a run. The MAIN checkout still uses shared
`plantaopro_test`, so two agents gating there still need serializing.

Stateless gates may run in parallel. If they still flake each other, serialize the whole gate stage:
implement in parallel, gate one PR at a time.

## §11 — Trap domains

The D1 negative list (adw-core §3) and the build-side depth envelope (adw-build §3.1). Mechanical on
both sides: one path prefix, then greps over the diff's added/changed lines.

| Domain | Match |
|---|---|
| migrations | path prefix `api/drizzle/` |
| money | `formatMoney\|money\.ts\|cents` |
| date/TZ | `date\.ts\|fromDateKey\|toDateKey\|toISOString\|getUTC\|new Date\(` |
| authz | `resolve\w*Access\|middleware/` |
| scope/fan-out | `scope.*(future\|all)\|applyTo` |
| settings allowlist | `SETTINGS_ALLOWLIST\|UserSettings` |
| transactions | `db\.transaction\|\btx\.` |
| live sync | `pg_notify\|fetchEventSource\|useSSE` |

Deliberately coarse proxies — a false hit costs a bounce to D2, the cheap direction. Tune from run
evidence, never toward judgment calls. The **money** row is also condition 4 of the merge gate
(`adw-build §3.7`), where a false hit costs the owner a merge by hand: `cents` above also matches
`accents`, and that held three past PRs of this repo whose lines named no money.

**`api/` and `packages/` were prefixes here until 2026-09-09 and are not any more** — the general
rule and the measurement are adw-core §3. `transactions` and `live sync` are the `api/` risks the
original grep set missed, which is why that was a swap rather than a removal. `packages/shared`
needs no row: a schema widening is the best gate-covered surface in this repo (`tsc` catches a
missing `pack:shared`, the integration test catches a silent strip), and the real trap it proxied
for — a DB column with no shared-schema field — is an *absence* no path match can see.

**Soft delete is deliberately not a row** despite being a real trap — measurement and reasoning in
adw-core §3. `api/CONVENTIONS.md` §13/§37 and the mandatory `test:integration` rule cover it.

Additional trap domains a critical pass names even when nothing above matches: analytics events.

## §12 — Running a single test

`npm run test:integration -t "name"` **drops the flag** and fails always. It needs `--`:
`npm run test:integration -- -t "name"`. And `-t` with a stale name exits 0 with everything skipped,
which reads as green.

Prefer file paths over `-t`, but a path list is not proof either. Vitest reports `No test files found`
(exit 1) only when **every** path argument misses; one stale path among several live ones, or a
directory argument, still reports the live ones as passed and silently drops the missing file.

A verify that must prove a unit's added files survived a later mutation needs an existence guard
before any gate runs:

```bash
for f in <paths>; do [ -f "$f" ] || { echo "VERIFY missing $f"; exit 1; }; done && <gates>
```

Modified files don't need this guard — a revert leaves the file on disk, so an existence check can
never fire on one. What covers them is the per-file mutation sweep (adw-build §3.2).

An aggregate-mutation red can be a database-state artifact rather than real proof. A reverted
migration `.sql` doesn't drop the index it already created in the worktree's test DB, so a fixture can
collide and red for the wrong reason. Confirm why a mutation red happened before banking it.

## §13 — Review layers and their standards docs

Read by `/adw:code-review` Phase 2. Classify each changed file; the union is `layers[]`.

| Pattern | Layer | Ref |
|---|---|---|
| `api/src/db/schema/` | DB schema | `api/CONVENTIONS.md`, `docs/backend_standards.md` |
| `api/src/handlers/`, `api/src/services/` | Business logic | `api/CONVENTIONS.md` |
| `api/src/middleware/` | Auth/middleware | `api/CONVENTIONS.md` |
| `api/src/routes/` | Route definitions | `api/CONVENTIONS.md` |
| `packages/shared/` | Shared schemas | `CLAUDE.md` |
| `src/components/`, `src/pages/`, `src/features/` | Frontend | `docs/ui_standards.md` |
| `src/hooks/`, `src/services/`, `src/stores/` | Frontend logic/state | `CLAUDE.md` |
| `api/migrations/`, `api/drizzle/` | DB migrations | `CLAUDE.md` §7 (idempotency) |
| `.github/workflows/` | CI/CD workflows | no standards doc — the workflow file IS the contract |

**Ignore** (these produce no layer): lockfiles, `assets/`, `*.svg`/`*.png`, `.md` docs (except
`.agent/tasks/**`), `.json` configs unless schema or migration.

## §14 — Risk scoring

Read by `/adw:code-review` Phase 3. Each row scores at most once.

| Signal | Pts | Detection |
|---|---|---|
| Auth/middleware code | +4 | Files in `api/src/middleware/` or matching `*auth*`/`*security*` |
| `api/src/db/schema/` touched | +4 | Schema = migration risk |
| `api/migrations/` or `api/drizzle/` touched | +4 | Migration DDL — idempotency required (CLAUDE.md §7) |
| `packages/shared/` touched | +3 | Cross-boundary schema change (front+back consume) |
| `api/src/handlers/` or `api/src/services/` | +3 | Business logic changes |
| `api/src/routes/` touched | +2 | Route/endpoint changes |
| Root config touched (`package.json`, `tsconfig*.json`, `vite.config*`, `drizzle.config*`) | +3 | Build/type/migration tooling |
| `.github/workflows/` touched | +5 | Ships to an environment, and NO other gate reads these files. Crosses the threshold alone, deliberately |
| `.claude/commands/`, `.claude/skills/`, a root `.claude/*.md`, `.claude/adw/profile/` or `.claude/rules/adw-rules-*.md` | +3 | Affects every future agent run — the `.claude/adw/profile/**` and `.claude/rules/adw-rules-*.md` entries cover the profile files |
| New feature (>3 added files) | +2 | `git diff --diff-filter=A --name-only` |
| >500 lines changed | +2 | `--stat` |
| >10 files changed | +1 | `--name-only` count |

**Why `.github/workflows/` scores +5 and not +3.** It is the only file class here that no gate reads:
`tsc` does not parse it, `eslint` does not lint it, `audit.sh` does not grep it, and a YAML scalar
that silently truncates on a ` #` is green everywhere until a release runs. Its two failure modes
are shipping broken code to production and stopping every release, and both land after review is
over. +5 crosses the `full` bar unaided so the tier never depends on the diff also happening to be
large — a deploy-workflow change is typically a handful of lines. Scored 0 before 2026-09-03: PR
#1134 rewrote the production deploy job and took the light path. The matching §13 layer row lands
with it and is not optional — without a layer, `layers[]` stays empty and the class is graded as prose.

## §15 — Review emphasis

Read by `/adw:code-review` Phase 4.

**Stack context to hand a review agent:** production npm-workspaces monorepo — React 19 / Vite
frontend (`src/`), Hono.js + PostgreSQL API (`api/`), shared Zod schemas (`packages/shared/`).

**Weight above style polish:** bugs and logic errors · `CLAUDE.md` / `api/CONVENTIONS.md` /
`docs/ui_standards.md` violations · cross-boundary schema sync (a DB column with no
`packages/shared/` field) · soft-delete misuse · transaction misuse (`db` instead of `tx`) ·
missing `notDeleted()` on management reads · missing analytics events on user-facing actions ·
missing TanStack Query keys · SSE listener cleanup.

**Composition check — read whole files, not only hunks.** For every changed file under
`api/src/handlers/**` or `api/src/services/**`, read its current full contents and ask what the new
code does to code it did not change. Two locally-correct hunks in one file can break each other: an
upstream block that resolves an omitted field to its current value makes a downstream
`=== undefined ? {} : …` no-op unreachable. That is #751's H2 — ~30 lines apart, both halves
correct, third occurrence of the class.

**Lane tier** (optional): `sonnet` or `opus`, the `model:` of `/adw:code-review`'s review lanes and of
`adw-build` §3.7's overlap review (adw-core §8). Absent → `sonnet`. This example names none.

### Blocking severity classes

A finding is upgraded from `Warning` to `Blocking` when its description names any of:

- migration without `IF NOT EXISTS`
- transaction using `db` instead of `tx`
- missing `notDeleted()` on a management read
- auth/middleware regression
- `any` type in production code
- secret/credential leak
- **a write path that persists a field the request did not mention** (an omitted field resolved to
  its current value, then written)
- **a fan-out or recurrence update** (`scope: 'future'`, bulk `.set()` over sibling rows, cascade
  writes)
- **a discharge / close / terminal-state transition**

The last three cover **silent data corruption** — the class that reaches no crash reporter and no
gate. Added 2026-07-18 because #751's H2 (`scope: 'future'` rewriting `end_date` on every forward
occurrence) would otherwise be graded `Warning`, and only `Blocking` is protected from calibration
suppression (`review-core.md` §6.6) and from unilateral rejection by the fixer.

## §16 — Project rule tables

Read by `/adw:code-review` Phase 5.2 (grep-shaped rules) and Phase 5.3 (structural, sub-agent).

### 16.1 — Backend (`api/`) — ref `api/CONVENTIONS.md`, `docs/backend_standards.md`

| # | Anti-pattern | How to detect | Severity |
|---|---|---|---|
| 1 | `db.` inside `db.transaction(tx)` callback | Grep `db\.(select\|insert\|update\|delete)` inside `db.transaction` blocks | Blocking |
| 2 | Missing `notDeleted()` on management read of soft-deletable table | SELECT on `users`/`teams`/`professionals`/`templates`/`fontes_pagadoras`/`infirmary_lists` without `notDeleted()` in management context | Blocking |
| 3 | `notDeleted()` in display JOIN | LEFT JOIN on soft-deletable table for embed should omit `notDeleted()` and add `isDeleted` flag (CONVENTIONS §37) | Warning |
| 4 | `:id` path param without validation | Missing `if (!id)` or `z.string().min(1)` | Blocking |
| 5 | `Record<string, unknown>` for update payload | Should be `Partial<typeof table.$inferInsert>` | Warning |
| 6 | Hidden field uses `.optional()` not `.nullish()` | Role-hidden fields need `.nullish()` + `!= null` diff (CONVENTIONS §38) | Blocking |
| 7 | Spread + denylist for public response | Should be allowlist of safe fields (CONVENTIONS §42) | Warning |
| 8 | Migration DDL without `IF NOT EXISTS` guard | `ADD COLUMN`/`CREATE TABLE`/`CREATE INDEX` lacking `IF NOT EXISTS` — CLAUDE.md §7. **`CREATE TYPE` and `ADD CONSTRAINT` also require guards but `audit.sh` does not grep them** — check those by reading the `.sql`, not by trusting the audit's green | Blocking |
| 9 | Missing `.js` extension in relative API import | `from '\.\./[^']+'` without `.js` suffix in `api/src/**` | Blocking |
| 10 | Response not using helpers | Returns raw `c.json` instead of `sendSuccess`/`sendCreated`/`sendNoContent` | Warning |

### 16.2 — Frontend (`src/`) — ref `docs/ui_standards.md`, `CLAUDE.md`

| # | Anti-pattern | How to detect | Severity |
|---|---|---|---|
| 11 | `if (!open) return null` before Dialog/Drawer | Early-return unmounts Radix tree → leaks `aria-hidden`/scroll-lock | Blocking |
| 12 | Flex/`<fieldset>` without `min-w-0` | Shrinkable child of flex/form layout missing `min-w-0` | Warning |
| 13 | Manual JS truncation (`substring + '...'`) | Should use CSS `truncate` class | Warning |
| 14 | New form using `useState` + custom debounce | New forms should use `react-hook-form` + `useFormAutoSave` | Warning |
| 15 | New user action without analytics event | Action handler in changed file calls API but no `analyticsService.trackEvent` after success | Warning |

### 16.3 — Cross-boundary (`packages/shared/`)

| # | Anti-pattern | How to detect | Severity |
|---|---|---|---|
| 16 | New DB column without shared Zod field | Column added in `api/src/db/schema/` not present in matching `packages/shared/src/schemas/*.ts` (frontend `Schema.parse()` silently strips) | Blocking |
| 17 | Fan-out update writes a field the request never mentioned | In any `scope === 'future'` / bulk-update block: an upstream line assigning `updateData.<field> = <existing/base value>` on **every** branch, feeding a downstream `<field> === undefined ? {} : …` no-op. The assignment makes the no-op unreachable, so a PATCH of an unrelated field rewrites `<field>` on every sibling row. Both halves read correct alone. Third occurrence of this class (`2205d105`, PR #751 H2, still live — Trello #167) | Blocking |
| 18 | State-transition assertion in a mocked handler test | A test under `api/src/handlers/__tests__/*.test.ts` (not `*.integration.test.ts`) that stubs the pre-state, stubs the post-state, then asserts the handler's `.set()`/`.values()` payload against that stub. It asserts the author's own belief back at itself and cannot detect divergence. Must be an integration test reading rows back from Postgres — CLAUDE.md "State-transition changes" | Blocking |

### 16.4 — Structural checks (sub-agent verification, not grep)

- **For new endpoints** (new files in `api/src/handlers/`): handler exists, route registered in
  `api/src/routes/`, Zod schema in `packages/shared/` if a new resource. User-facing actions have a
  corresponding analytics event (`docs/analytics_standards.md`).
- **For new SSE listeners** (`fetchEventSource` / `useSSE` / `useEnfermariaSSE` in changed files):
  the `useEffect` return calls `.abort()` on the `AbortController` (`src/hooks/useSSE.ts`). This app
  has no `new EventSource` — cleanup is abort, not close.
- **For new TanStack Query mutations:** `onSuccess` invalidates the relevant query key(s), or the
  query keys are documented in the PR.
- **For new Drizzle migrations** (`api/drizzle/migrations/*.sql`): DDL is idempotent
  (`IF NOT EXISTS` / `DO $$ EXCEPTION`); multi-table operations wrapped in a transaction whose body
  uses `tx`, not `db`.
- **For new shared Zod schema fields:** `npm run pack:shared` artifacts committed, or the PR notes
  it must be re-packed.

## §17 — Convention doc routing

Read by `/adw:code-review` Phase 6.2 — where a convention `Insert` draft is targeted.

| The finding's surface | Target doc |
|---|---|
| `api/` | `api/CONVENTIONS.md` |
| `src/` | `docs/ui_standards.md` |
| cross-cutting / a forbidden-pattern table entry | `CLAUDE.md` |
| analytics | `docs/analytics_standards.md` |
| backend architecture | `docs/backend_standards.md` |

### §17.1 — Enforcement

Read by `/adw:code-review` Phase 6.2 step 5. Optional: omit it and no enforcer is drafted. Lists each
mechanism that turns a written rule into a red gate, and which written rules each one checks, so the
review can see a rule with no check.

| Mechanism | Shape of a new check | Rules it checks |
|---|---|---|
| `scripts/audit.sh` | one grep check: id, pattern, path glob, severity | `CLAUDE.md` forbidden-pattern table rows 1–6 |
| `api/test/architecture.test.ts` | one `it()` per rule, path allowlist with a reason per entry | `api/CONVENTIONS.md` §13, §37 |

Rules with no check, and why (a new rule lands here or in the table, never in neither):

| Rule | Why no check |
|---|---|
| `CLAUDE.md` "no PII in analytics events" | needs the event payload at runtime |

## §18 — Disposable state

Read by `/adw:cleanup` Phase 3. Everything a session can leave behind **besides** worktrees and
branches, which `/adw:cleanup` handles on its own. adw-build Phase 5 reads the one line below.

**Provisioned files:** none. Read by adw-build Phase 5, which passes each path to its cleanup
script as `--provisioned`. A tracked file that §4's provisioning rewrites in every worktree (a
lockfile an install step re-stamps) goes here; the script restores it before it removes the
worktree. Any other change keeps the worktree. Here §4's provisioning leaves `git status` clean
(it writes only ignored paths), so the line is `none`.

### 18.1 — Inside the worktree — reclaimed for free

A worktree's Vite/Vitest/tsc caches live in its own `.cache/` (`scripts/cache-dir.ts`, Trello #228),
which is gitignored. `git worktree remove` reclaims them with the directory. **No separate sweep,
and no leaked directory per worktree.**

### 18.2 — test-env stacks

| | |
|---|---|
| **Discovery** | `find "$MAIN" -type d -name .test-env` |
| **State record** | `<dir>/state.env`, keys `ST_apiPort ST_frontPort ST_apiPid ST_frontPid ST_testDb ST_envLocal …` |
| **Liveness probe** | `lsof -tiTCP:"$ST_apiPort" -sTCP:LISTEN` (and the front port) — any hit ⇒ live |
| **Teardown** | `bash "<root>/scripts/test-env.sh" down` — no preflight; safe even with a missing `.env` or docker down. It also restores `.env.local` and drops the guarded DB |
| **Name guard** | `^plantaopro_test_[A-Za-z0-9_]+$` |
| **Off-limits** | the dev DB `plantaopro` |

Fallback when the script errors or the worktree is already gone — read `state.env` and do it by hand:

```bash
source "<dir>/state.env"
for p in "$ST_apiPort" "$ST_frontPort"; do [ -n "$p" ] && kill $(lsof -tiTCP:"$p" -sTCP:LISTEN 2>/dev/null) 2>/dev/null || true; done
[[ "$ST_testDb" =~ ^plantaopro_test_[A-Za-z0-9_]+$ ]] && \
  docker exec plantaopro-db psql -U plantaopro_user -d postgres -c "DROP DATABASE IF EXISTS \"$ST_testDb\" WITH (FORCE)" 2>/dev/null || true
```

### 18.3 — Shared sweep: orphan test databases

Run **once**, at the end of `/adw:cleanup` Phase 5, excluding every DB owned by a kept LIVE stack.
Skip silently when the `plantaopro-db` container is not running.

```bash
KEEP=<'|'-joined ST_testDb of every kept LIVE stack>   # glob alternation for the `case` below
docker exec plantaopro-db psql -U plantaopro_user -d postgres -tAc \
  "SELECT datname FROM pg_database WHERE datname LIKE 'plantaopro_test_%'" \
| while read db; do
    case "$db" in $KEEP) continue;; esac
    [[ "$db" =~ ^plantaopro_test_[A-Za-z0-9_]+$ ]] && \
      docker exec plantaopro-db psql -U plantaopro_user -d postgres -c "DROP DATABASE IF EXISTS \"$db\" WITH (FORCE)"
  done
```

`docker exec … psql` with a heredoc needs `-i`; without it the heredoc runs nothing and exits 0.
The form above passes `-c`, so it is unaffected — keep it that way.

## §20 — Visual port loop (optional)

A profile that keeps this section declares a render loop, and `/adw:init` then proposes
`shape: port` units (adw-core §3). **Delete the whole section unless the repo has one**: absent →
no unit may take `shape: port`. A repo that ports screens from a design reference fills every row
below with a value, not with the description (adw-core §2 calls that a complete §20):

| | |
|---|---|
| **Renders** | one command that renders several screens in one build; add its output path to §18 (disposable state) |
| **Fast mode** | how to make the same command render fast (an env var), for rounds and the mutation check |
| **Gate mode** | the same command without it: the only render a screen is graded on; and the most minutes it may take (`/adw:build` waits that long, then kills it) |
| **Score** | the compare command, its exit codes and its threshold |
| **References** | how the design reference is rendered, once per screen, into a path that a linked worktree and a fresh verify worktree (§4) also read |
| **Port surface** | the path globs a port unit's production diff must stay inside |
| **Stop rule** | when a round loop stops without a pass (plateau, thrash), and **a maximum number of rounds**: required, an incomplete §20 refuses every port unit (adw-core §2) |

Plus a fail-closed `verify` template for several screens: delete the previous renders, render
them all in one build, then `&&`-chain one score per screen, each exiting 1 on an empty score. Every part
that names a screen (its score, and any per-screen delete or filter) is a per-row part that
`/adw:init` repeats for each row. Its first token must be on §5's allowlist (adw-init Phase 4); wrap it in `bash -c '…'` otherwise.

## §21 — App smoke (optional)

A profile that keeps this section declares a runner that drives the built app through a case file,
and `/adw:build` §3.8 then walks the `## Smoke` cases of every independent and final PR, checks each defect the walk reports, and fixes the ones that hold up.
With a `Hunt` row, §3.9 also runs one full sweep on each such PR that owes one.
**Delete the whole section unless the repo has one**:
absent → no smoke runs and nothing about it prints. Fill every row with a value, not with the
description:

| | |
|---|---|
| **Launch** | how to start one smoke, unattended: a command, or a tracked skill and its arguments, taking the PR number, the head sha, a case file, a device list and, when the PR lists screens, a screens file (adw-build §3.8 passes `--screens <file>`; the runner keeps one image per listed screen and device in the Evidence row's `screens/`). It refuses a build that talks to production, edits no code, commits, pushes and posts nothing, and never reports by typing into the caller's terminal or chat: the caller is an agent, and that text would reach it as if the owner wrote it. Say where it prints every value the rows below need (a run directory, a slot, a run name, and its herdr agent name `e2e-<slug>`, 32 characters at most, which adw-build §3.8 and §3.9 use to close the sweep's pane). A runner that walks in a herdr pane starts it with `<plugin>/scripts/adw-e2e-pane.py start`, never `herdr pane run`, which `adw-guard` denies; say which directory and brief file it passes. And say at which point of it the Driver probe runs: after the devices boot and the app installs, before the walk. When the runner holds a lock, it prints `adw-lock: taken <epoch>` when it takes it, and `adw-lock: held by <holder> since <epoch>` before it exits when another walk holds it (adw-build §3.8) |
| **Cases check** | a command that reads a case file in adw-build §3.5's shape and exits 0 when the runner can walk it, non-zero with the reason when it cannot |
| **Devices** | the device classes the runner offers, each by its token (the name the runner gives it, such as `iphone17` or `phone-width`), the simulator or emulator runtimes it is valid on (tested, with the date and the driver version), how a case's `Device` line maps onto them, and the set used when no case names one. A `## Screens` row names only tokens a case walks, never a case's `Device` word (adw-build §3.5, checked at §3.8) |
| **Driver probe** | a command, run once per device before the walk, that taps one control, then reads back the screen that tap must open, and exits non-zero when it did not open. A read alone is not a probe: a driver can read a screen and still refuse every tap (adw-build §3.8) |
| **Data** | what data exists when the runner starts (accounts, a seeded fixture), and how a case gets the data its Preconditions name that the fixture lacks. A scratch DB; a template clone of real data is never allowed for a walk whose images leave the machine (adw-build §3.8 posts them on the PR). Never production data, never a person's own account |
| **Wait test** | a shell test, judged by its exit status alone (its output is discarded), that is true once THIS walk has finished and released what it holds (devices, its lock), so the next smoke can start. Another walk's lock does not make it false |
| **Result** | the file the run writes; its verdict line; which of its table rows are defects and with what severity, which are gaps, and which are neither; how to count the cases that passed; and which line in it shows the driver was lost mid-walk. A `blocked` case is a gap row that names its `AC-<n>`: one whose data or driver could not be made, and one whose change no walked device runs (the Renders row). Such a case never reads `pass` |
| **Evidence** | for a defect row, where the files that show it are: the image a row cites, or the entry it cites and the image that entry names, with the directory each path is relative to, and which line of an entry holds the path. The §3.8 refuter opens those images and judges from them, not from the walk's own words. Also where the files showing a defect row are, and `screens/`: one image per `## Screens` pair (adw-build §3.5), named `SCREEN-<n>-<device>.png`, passed or failed |
| **Audit** | a command that checks the result's evidence (the screenshots it cites exist, the build is the one asked for), and its exit codes |
| **Max minutes** | a whole number: the longest one walk may run, counted from the runner's `adw-lock: taken` line, or from before Launch when there is no lock; `/adw:build`'s relay runs Abandon at its first wait check past it, and on any Launch that stops before the walk |
| **Stall minutes** | optional: a whole number, 1 or more. A walk, or a hunt, that writes no file in the Progress folder for this long is stopped as stalled, before Max minutes. Set it longer than the runner's longest quiet step, and Max minutes well above a normal walk: it is then only the backstop. No row → no stall check, and Max minutes alone ends a walk |
| **Progress** | required with `Stall minutes`: the one folder this walk writes to from launch to result, such as its run directory, as an absolute path that exists once Launch returns. Any new or changed file in it, at any depth, is progress, so the build and stack logs written before the first screenshot belong there too. Nothing but this walk may write to it |
| **Cases so far** | optional: a command that prints, for a walk that was stopped, a count line and one line per case: passed, failed, blocked or not reached. It needs a runner that saves each case's result when the case ends. adw-build §3.8 runs it after Abandon and puts its output in the PR body; the smoke still reads `not run`, so the merge gate holds the PR |
| **Abandon** | what to run when a walk is stopped, at Max minutes or as stalled: stop the run, keep its Progress folder, release what it holds, and print the last state it reached |
| **Build floor** | a command that exits 0 when the host can finish a build now (enough free memory, no other build running) and non-zero with the reason when it cannot. The relay runs it before Launch and waits on it up to Max minutes, and never longer than 120 |
| **Second account** | optional: the roles the walk can sign in as (the default first) and the command that switches a device to another, so a case that needs two users switches in its steps |
| **Lock** | optional: the command that takes the runner's lock, the one that releases it, and the lock file, whose existence means a walk or a build holds the host. The relay waits on the file while a walk is queued (adw-build §3.8) |
| **Renders** | optional: which code each device runs, and a command that prints, one per line, each file of a PR's diff that it cannot show a device above runs: code for another platform, or one implementation of a screen that the devices draw with another (a Compose screen that iOS draws with a SwiftUI twin). It fails closed: a file it cannot place prints, a deleted file it would need to read prints, and a step that fails (the diff, the sha) exits non-zero, which clears no file. State both forms of its input: the open PR's (`gh pr diff <N> --name-only`), and the one adw-build §3.5 uses before the PR exists (`git diff --name-only <base>...<sha>`). A file it prints by mistake only holds a PR. adw-build §3.5 runs it before the cases are final, and the runner before the walk: a case whose change is only in printed files is `blocked`, and a listed screen whose change is only there gets no image and a gap row that names its `SCREEN-<n>` |
| **Hunt** | optional: how to start one full sweep of the app with no case file, unattended: a command, or a tracked skill and its arguments, taking the PR number and the head sha. It keeps Launch's rules (no production, no commit, push or post, nothing typed into the caller), runs on a scratch database with the AI stub, takes the lock, and names its herdr agent `e2e-<slug>` (32 characters at most) and says where it prints that name, so ADW can close its pane. Its Result file has a `Lanes:` line that ends `<n> lanes failed`. No `Hunt` row means the repo cannot hunt (adw-build §3.9) |
| **Hunt paths** | optional: path globs in backticks, for login and permissions, money, and how data is written or deleted. A PR whose diff matches one owes a hunt when its spec has no `e2e:` line |
| **Hunt max minutes** | required with `Hunt`: a whole number, the longest one hunt may run, counted as Max minutes is |

## §22 — Card tracker (optional)

A repo whose intents name a Trello card or a Linear issue (adw-core §10) lists the status names the run
moves it between. **Delete the whole section unless the repo uses a tracker**: absent → the run warns
once and never moves a card. Each name is the column (Trello) or status (Linear) exactly as the board
or team shows it; the run does not guess. Fill only the tracker rows the repo uses.

| Tracker | `started` | `review` | `done` |
|---|---|---|---|
| Trello | `Doing` | `Review` | `Done` |
| Linear | `In Progress` | `In Review` | `Done` |

`started` is where the card goes when `/adw:build` begins. `review` is where it goes when a PR the
owner must merge is open. `done` is where it goes when the run merged every PR itself (`merge: auto`);
after a merge by hand the owner moves it.

## §23 — Visual verify (optional)

A profile that keeps this section declares how to render the app's states and how to compare a crop
of a render with a design image. `/adw:build` §3.2a then runs the scoped compare on every unit whose
spec has a `## Visual scope` table, and `/adw:init` writes that table for every unit of an intent
with `designs:`. **Delete the whole section unless the repo has a render command**: absent → no
compare, no sign-off, nothing about it prints. Fill every row with a value, not with the description:

| | |
|---|---|
| **Renders** | one command that renders named states of the app at a worktree's head and writes one image per state; how a state is named (the `state` column of a row); where the images land (add that path to §18); its exit codes; it must finish inside one Bash call (600000 ms) |
| **Size** | the render size and the design image size, and how an area on one maps to the other: when a crop can use the same `x,y,w,h` on both, and when a row needs `@x,y,w,h` for the design |
| **Compare** | the command that prints the RMSE of one crop of two images, and its scale (0 to 1, say) |
| **Side by side** | the command that makes one image of the design (or the base render) beside the render, for a row that is not `pass` |
| **References** | where the design images are, how they are named, and how a worktree and a fresh verify worktree (§4) read them |
| **Guard capture** | how the implementer renders `<BASE>` for the `G` rows before its first code edit, in its own worktree, and where it keeps those images (outside the worktree); what happens when a state does not exist at `<BASE>` |
| **Limits** | the RMSE limit of a `V` row and of a `G` row, or `baseline` when none is calibrated: the owner's first sign-off then records each measured value, times 1.05 (at least 0.0001), as that row's limit |
| **Max rounds** | a whole number: the most render-compare-fix rounds one loop may run |
| **Sign-off** | `end of run` (every unit builds without a stop; after the last one the owner gets one pack, before, after and goal images for every row, and signs off once, before any PR merges into a base; `before verify` is read as `end of run`) or `none` |
| **Blind spots** | which changed files no §5 gate sees (so the compare is their only check), and what a render cannot show; the second list goes to the PR's `## For your check` (adw-build §3.5) |

## §24 — Registry files (optional)

A profile that keeps this section lists the files that several units change at once and that a
command can merge for them: manifests (one row per tracked thing) and the counts or ratchet
ceilings derived from those rows. adw-core §4.1 then lets units that share only these files build
in parallel, and `/adw:build` settles their merge with the command below (adw-build §3.1, §3.7,
Phase 4). **Delete the whole section unless the repo has such files and that command**: absent →
every shared file is shared code, as before. Fill every row with a value, not with the description:

| | |
|---|---|
| **Paths** | the registry files, as git pathspec globs, each quoted where the contract pastes it (`'config/audit/*-parity.tsv'`). A file qualifies only when every line of it is a row or a count that Regenerate owns. A file that also holds code qualifies only if Regenerate refuses every conflict outside its count lines. A §7 gate file never qualifies: a unit that changes one is `blocked` (`pr-ready` §4.2) |
| **Regenerate** | one command, run from a tree's root, that rewrites every count from the rows. In a tree where a `git merge` stopped, it first settles each conflicted registry file row by row: for each row key, the side that changed it from the merge base (git's index stages 1, 2 and 3); the same key changed on both sides → exit non-zero. **A ceiling only goes down:** it writes the lowest of the recount and every value the file holds (both sides of a merge), never a higher one, so a unit that adds a row stays red under the Check gate. It reads and writes registry paths only: no build, no test, no network, done inside one Bash call. Its exit codes |
| **Check** | the §5 gate that goes red when a registry file disagrees with its sources: a count above or below its rows, a row with nothing behind it. `/adw:build` runs it on every tree a registry resolution or a registry overlap produced, obligated or not |

Example shape, from a Kotlin mobile repo: a parity test reads `config/audit/<host>-parity.tsv`, one
row per screen element with a status, and checks that each host's `baselineMax` in a Kotlin file
equals its count of `baseline` rows. Paths lists the TSVs and that Kotlin file; Regenerate is a
script that merges TSV rows by key and lowers each `baselineMax` to its recount; Check is the JVM
unit-test gate that runs the parity test. A repo can also drop the stored ceiling and have the test
compare its count with the base's: then only the TSVs are registry paths.

## §25 — Own review (optional)

A repo whose pull requests need a different review names it here. **Delete the section otherwise**:
absent → `/adw:code-review`. `pr-ready.md` §2 states what the command must do.

| Role | Value |
|---|---|
| **review command** | the command or project skill, with its slash (`/reviewing-contract-prs`) |
