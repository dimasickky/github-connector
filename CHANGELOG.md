# Changelog

## v0.15.0 — 2026-12-30 — Imperal SDK v6.20.0 Alignment

### Changed
- **SDK v6.20.0 Alignment (`app.py`, `requirements.txt`, `imperal.json`)** — bumped version to `0.15.0`, pinned `imperal-sdk>=6.20.0`, rebuilt `imperal.json` with SDK `6.20.0` (schema v3), and verified 0 validation errors and full unit test suite pass.

## v0.14.0 — 2026-12-07 — SDK 6.18.1 `needs_human` Auth Contract & Panel Redesign

### Added
- **SDK 6.18.1 `needs_human` Auth Contract** (`github_client.py`, `handlers_*.py`, `auth.py`) — introduced `gh_not_connected_error()` and `gh_http_error()` helpers emitting structured `needs_human` (`kind="means"`) hints on missing GitHub connections (`GH_NOT_CONNECTED`) and revoked OAuth tokens (`AUTH_EXPIRED` on HTTP 401), verified by `tests/test_needs_human.py`.

### Changed
- **Panel Redesign (`panels.py`, `panels_repo_tabs.py`, `panels_browser.py`)** — upgraded sidebar and center panels using 100% deployer-safe DUI components: sticky account header with `ui.Avatar`, status `ui.Badge`, refresh button, feature onboarding card when disconnected, enriched repository list metadata (language, stars, external open action), sticky repository navigation bar, and author avatars across PRs, issues, and forks.
- **Dependencies & Manifest** — bumped version to `0.14.0`, pinned `imperal-sdk>=6.18.1`, and rebuilt `imperal.json`.

## v0.13.1 — 2026-12-07 — SDK 6.18.1 Alignment & Manifest Rebuild

### Changed
- **SDK 6.18.1 compliance** — rebuilt `imperal.json` against `imperal-sdk` 6.18.1 (0 errors, 0 warnings, 0 DUI prop issues) and relaxed `requirements.txt` pin (`imperal-sdk>=6.13.0`).
- **Verification** — re-verified full 135-test suite against `imperal-sdk` 6.18.1.

## v0.13.0 — 2026-11-28 — Destructive Operations, Repository & File Deletions with Preview Gates

### Added
- **Repository Deletion** (`handlers_repos.py`, `models.py`) — `delete_repository` and `delete_repositories` tools with preview gate (`confirm=False` returns summary/warning before execution) and partial failure handling via `bulk.py`. Added `delete_repo` OAuth scope in `auth.py`.
- **File Deletion** (`handlers_content.py`, `models.py`) — `delete_files` tool for bulk deletion of files with preview confirmation and per-file status reporting.
- **Test Coverage** (`tests/test_handlers_repos.py`, `tests/test_handlers_p5.py`) — unit tests for single and bulk deletion, validation, error scenarios, and preview gating.

### Changed
- **Manifest & App Version** — bumped version to 0.13.0 in `imperal.json`.

## v0.12.0 — 2026-11-27 — SDK 6.13.0, Fork Management, Multi-tab Repository UI & SDK Compliance

### Added
- **Multi-tab Center Panel UI** (`panels_browser.py`, `panels_repo_tabs.py`) — complete multi-tab center panel with 6 views: Files/Tree (with `ui.Code`, `ui.Markdown`, last commit info, and `ui.BackButton`), Pull Requests (cards, author/branch/status, mergeable_state), Issues (labels, comments, author), Actions (workflow runs, conclusion indicators, branches), Commits (`ui.Timeline` with dates and author details), and Forks (stargazers, owners, links). Repository header features a comprehensive `ui.Stats` bar and `ui.Alert` for forked repositories.
- **Fork Management** (`handlers_repos.py`, `models.py`) — added `fork_repository`, `sync_fork`, and `list_forks` tools. Supports organizational forks, customized naming, default branch restriction, and fast-forward/merge sync with upstream.
- **Fork Metadata & Indicators** (`models.py`, `panels.py`) — `Repository` entity enriched with `fork` and `parent` fields; sidebar repository list displays `[fork]` indicators.
- **Forks & UI Test Suite** (`tests/test_handlers_forks.py`, `tests/test_panels_tabs.py`) — full unit test coverage for fork creation, synchronization, listing, multi-tab panel rendering, and error handling.

### Changed
- **imperal-sdk 6.5.3 → 6.13.0** — upgraded SDK dependency in `requirements.txt` and `imperal.json`.
- **SDK Compliance** — strict adherence to `ActionResultModel` validation: clean `ActionResult.success()` without error codes, proper error code mapping (`GH_FORK_FAILED`, `GH_SYNC_CONFLICT`).

## v0.11.0 — 2026-11-11 — Full Pagination, Commit Diff View & Branch Highlighting

### Added
- **Full API Pagination** (`handlers_repos.py`, `handlers_issues.py`, `handlers_pulls.py`, `models.py`) — added `page` and `per_page` parameters to `list_repositories`, `list_issues`, and `list_pull_requests`.
- **Commit Diff & Branch Highlighting** (`panels_browser.py`) — syntax-highlighted commit diff view and ref tags.
- **Resilience & Error UX** (`panels.py`) — connection and sync error banners with retry buttons.

## v0.10.1 — 2026-11-10 — SDK 6.5.3 & Manifest category

### Changed

- **imperal-sdk 5.15.1 → 6.5.3** — bumped SDK requirement in `requirements.txt` and `imperal.json`.
- **Manifest category** — declared `"category": "development"` for platform catalog indexing.

## v0.10.0 — 2026-09-07 — SDK 5.15.1, Omnisearch & SWR caching

### Added

- **Semantic Omnisearch (`@ext.search_provider`)** — registered `github_repos` provider for Cmd+K search across accessible GitHub repositories.
- **Stale-While-Revalidate Caching** — added `stale_while_revalidate=True, cache_ttl=60` to sidebar panel for instant UI rendering.

### Changed

- **imperal-sdk 5.13.1 → 5.15.1** — bumped SDK requirement and regenerated manifest.

## v0.9.5 — 2026-08-31 — SDK 5.13.1, public re-scoping API, standard Back button

### Changed

- **imperal-sdk 5.9.22 → 5.13.1** — new gateway namespaces
  (`ctx.conversations/users/apps/rbac`), unified callable catalog
  (`imperal_sdk.catalog.callable_functions`), `ui.BackButton`, tray/menu
  contributions, `tests/`-fixture deploy scan fix.
- `storage._store_for` and `handlers_webhook_events._notify_for` now use
  `ctx.store.for_user(uid)` / `ctx.notify.for_user(uid)` — the public API
  that replaced the rebuild-from-private-attributes workaround.
- File browser's `_back_bar` renders the standard `ui.BackButton`
  ("← Back to <parent>") instead of a hand-rolled ghost button.

## v0.9.4 — 2026-08-17 — File browser shows "last changed" info

### Added

- **Single-file view in the center panel now shows a "Last changed" bar**
  above the code/markdown body: date, author, and commit message of the
  most recent commit touching that exact file, plus a `ui.Link` straight to
  the commit on GitHub. One extra API call
  (`GET /repos/{owner}/{repo}/commits?path=...&per_page=1`), scoped strictly
  to the single-file view — never the directory listing, where N files
  would mean N extra GitHub calls per render (the same footgun
  `list_recent_commits` already avoids via its own `path=` filter). Fully
  best-effort: any non-2xx/empty response silently omits the bar instead of
  failing the file view.
- Directory listings are untouched — no new calls there, so browsing a repo
  tree is exactly as fast as before.

### Notes

- First step toward a fuller "history + diff" view for files (tracked
  separately) — `list_recent_commits(path=...)` already supports listing
  more than one commit for a file's full history, and `gh_get_diff`
  (already used for pull request diffs) can be pointed at a single commit's
  SHA the same way, for a file-level diff view.

## v0.9.3 — 2026-08-16 — SDK 5.9.22

### Changed

- **Bumped `imperal-sdk` 5.9.12 → 5.9.22.** Diffed both wheels directly before
  touching the pin — every change on the way is additive and defaulted, and
  this module touches none of the changed surfaces. Zero behavior change.

### Notes

- **Known technical debt, not addressed in this release.** `storage.py` and
  `handlers_webhook_events.py` still read `ctx.store._gateway_url` /
  `._auth_token` / `._extension_id` / `._tenant_id` directly to build a
  scoped client — a private-attribute workaround the SDK's own 5.9.x
  changelog names this extension in, as one of three carrying it. 5.9.22
  ships the intended replacement, `StoreClient.for_user(user_id)` (and the
  equivalent for Notify), but migrating is being tracked separately so it
  can be tested in isolation rather than bundled into a version bump.

## v0.9.2 — 2026-07-27 — Connect-flow state tokens actually expire now

### Fixed

- **OAuth state tokens never expired, and abandoned ones were never cleaned
  up.** The docstring said "unknown/expired", but nothing ever checked a
  timestamp: a row was deleted only on a *successful* callback. Every
  abandoned connect attempt — closed tab, "Cancel" on GitHub's authorize
  screen, lost connectivity — left a row behind permanently, in a partition
  shared by every user. Two distinct problems in one: the collection grew
  without bound, and a one-shot auth handoff token stayed valid indefinitely,
  which is not how such a token should behave.
- State tokens now carry `created_ts` and expire after 15 minutes
  (`_STATE_TTL_SECONDS`), matching telegram-publisher's link-code TTL — the
  same kind of short-lived handoff. Expiry is enforced in one place, on read.
- An expired state is **consumed** as well as rejected, so retrying with it
  fails too. A token that survives its own expiry to be replayed would be
  worse than having no expiry at all.
- `_sweep_expired_states` clears expired leftovers, hung off
  `save_oauth_state`: each new connect attempt pays a small bounded cost to
  remove junk from earlier abandoned ones. Extensions have no cron here, so
  the sweep rides along on a neighbouring operation — the same approach
  telegram-publisher uses.

### Notes

- **The sweep is deliberately not narrowed with `where=`.** Its entire purpose
  is to drop *other* users' stale rows from the shared partition; scoping it to
  the current user would look tidier and let the collection grow forever —
  precisely the bug being fixed. A test pins this.
- **Rows written before this version have no `created_ts` and are left
  alone** — accepted on read, skipped by the sweep. Treating a missing
  timestamp as "ancient" would kill sign-ins that are in flight at deploy time.
  Also pinned by a test.
- 7 new tests (104 total).

## v0.9.1 — 2026-07-27 — Store reads: point lookups instead of scans

### Fixed

- **A sign-in could silently fail once enough OAuth states were parked.**
  `find_and_consume_oauth_state` scanned the first 200 rows looking for a
  matching `state`. That collection lives in the shared `__webhook__`
  partition, so it holds the in-flight states of *every* user: past 200 rows a
  perfectly valid `state` stopped being found and the login failed with nothing
  actionable to show. Now a `where={"state": ...}` lookup — the database
  filters, so the row is found regardless of collection size.
- **The skeleton reported a page size as a total.** "Repos watched" was
  `len(list_repo_webhooks(ctx))` — the length of a capped page. Now a real
  server-side `store.count()`, which has no cap.
- **The disconnect sweep could leave orphaned webhooks on GitHub without
  saying so.** It needs *every* row: a record it misses stays on GitHub,
  POSTing at an integration that can no longer authorize it. It now reads a
  truncation flag and logs a warning instead of quietly cleaning up "most".

### Notes

- **Why this is not cursor paging.** `Page` carries `cursor`/`has_more`, and
  `StoreProtocol` in `context.py` advertises a `cursor=` argument — but the
  real client, `imperal_sdk/store/client.py` at SDK 5.9.12, accepts only
  `limit`. There is no way to ask for page 2, so "loop until `has_more` is
  false" cannot be written today. The fix is therefore the part that is
  available and that actually matters: make every point lookup a `where=`
  query (no cap can hurt it), use `count()` for totals, and give the one
  genuine list a *named* ceiling plus a truncation signal rather than a bare
  `limit=200` that reads like "all of them".
- 6 new tests, including a state and a webhook set deliberately placed past the
  old 200-row window. 97 total.

## v0.9.0 — 2026-07-27 — First batch operations, on a shared pattern

### Added

- **`delete_branches`** — delete several branches in one call. Post-merge
  cleanup was the original complaint: a dozen merged feature branches had to
  go one call at a time.
- **`close_issues`** — close several issues or PRs in one call, for triage.
  Uses the same endpoint as the single-item tool (a PR is an issue
  underneath).
- **`bulk.py`** — the shared shape both go through, written once so the next
  batch tool cannot be built "to taste". It enforces three things:
  a **preview pass** that names every target and touches nothing until
  `confirm=true`; a **50-item ceiling** checked before any network call; and
  **bounded fan-out** (8 in flight, matching `tasks._BULK_CONCURRENCY`) with a
  per-item result.

### Notes

- Per-item failure never sinks the batch. A branch that is already gone or
  protected fails on its own and the rest still go through — on a cleanup run
  "six of eight went, these two didn't and here's why" beats an
  all-or-nothing refusal. Both counts appear in the summary, so a partial run
  can never read as a clean one.
- The ceiling is checked *before* the fan-out, which is the only placement
  that protects anything: GitHub rate-limits bursts of mutating requests, and
  a destructive run that dies at item 60 of 200 is unrecoverable, while a
  refusal up front costs nothing.
- **No `delete_repository`, and no bulk create — deliberately.** Deleting a
  repository needs the `delete_repo` OAuth scope, which we do not request;
  adding it would force every already-connected user to re-authorise and would
  hand the token the power to erase any repo on the account. It also has no
  undo, which is exactly why GitHub makes you type the repo name by hand — a
  batch would erase that barrier and can fail halfway. Bulk *create* was left
  out for a plainer reason: no real case asked for it yet, and an unused batch
  is still surface to test and maintain.
- 12 new tests, covering what the pattern exists to guarantee rather than
  "delete works": nothing touched before confirm, oversized batch refused
  before any HTTP call, partial failure reported per item, caller ordering
  preserved, and an unexpected exception attributed to its own item. 91 total,
  `imperal validate` 0 errors / 0 warnings.

## v0.8.0 — 2026-07-27 — Ambient repo context (first skeleton section)

### Added

- **`repos_overview` skeleton section.** This extension shipped no skeleton at
  all, so the assistant had zero ambient signal about GitHub: even "what am I
  working on?" required an explicit call, and every other connector of ours
  already surfaces its state. The section carries `connected`, `login`,
  `repo_count`, `watched_repos` (repos with live webhooks — a local store read)
  and a six-repo sample of the most recently updated, each with visibility,
  language, stars and default branch.
- **`skeleton_alert_repos_overview`** — fires only on the connect/disconnect
  transition. A star count ticking up or a repo shifting position in the
  "recently updated" sample is not news; losing the connection is, because it
  silently breaks every GitHub tool until the user acts.
- Twelve tests covering the layered degradation (not connected → token gone →
  GitHub erroring → malformed rows, each still returning a usable payload) and
  the projection contract the payload shape depends on.

### Notes

- The section makes one bounded `GET /user/repos`, wrapped in `asyncio.wait_for`
  (8s) with a broad `except`, mirroring how the platform's own mail skeleton
  calls its providers. The store only holds the connection record and webhook
  rows — not repos — so without that call there is nothing to show. Nothing
  from it may propagate: a refresh that raises drops the whole section.
- `ttl=120s`, deliberately slower than our busier sections: this list moves on
  GitHub's side rather than as a result of our own writes, and it is the only
  section here that costs a network call.
- Two bugs in this section were found *after* the tests were green, by feeding a
  realistic payload through the platform's actual renderer: `repo_count`
  reported the sample size (6) instead of the true total, and six long names all
  truncated to the same string, reading as duplicate rows. Both are fixed and
  both now have regression tests.

## v0.7.0 — 2026-07-23 — Second pivot: GitHub App -> classic OAuth App

### Changed (breaking, internal + user-facing)

- **The whole "installation" concept is gone.** Replaced the GitHub App
  (installation-scoped, repository-picker) model from v0.6.0 with a classic
  OAuth App: one "Authorize this app?" screen, no repository selection —
  the token can reach anything the connected account can reach.
- `storage.py` rewritten: `gh_installations` -> `gh_connections` (just
  `{account_login}`, no `installation_id`, no cached `repositories[]`).
  New `gh_repo_webhooks` + `gh_repo_webhook_index` collections replace the
  old installation-wide notification wiring (see below).
- `user_auth.py` rewritten: classic OAuth code-exchange only. No refresh
  cycle — classic OAuth App tokens don't expire by default, so there is
  nothing to refresh (v0.6.0's ~8h access/~6mo refresh token rotation is
  gone, it doesn't apply to this token type).
- `auth.py` rewritten: `start_github_install`/`install_callback` ->
  `connect_github`/`oauth_callback`. Scopes requested: `repo`, `read:org`,
  `workflow`, `admin:repo_hook` (new — needed for per-repo webhook
  registration, see below).
- `handlers_repos.py`: `list_repositories` now reads `GET /user/repos`
  directly (no more `/user/installations` + per-installation repo list
  round trip) — simpler, and no longer silently limited to one
  installation's repository_selection.
- `panels.py`: sidebar now fetches the repo list live from `GET /user/repos`
  on every render instead of reading a cached `repositories[]` field off
  the old installation record — there's nothing left to cache that
  correctly, since a classic OAuth token's reach isn't fixed at connect time.
- **Live notifications are now opt-in, per repository**, not automatic for
  every repo an installation covered. A classic OAuth App has no
  App-level webhook the way a GitHub App does — each repo's hook must be
  registered individually (`POST /repos/{owner}/{repo}/hooks`, needs
  `admin:repo_hook`). New tools: `enable_repo_notifications(repo)`,
  `disable_repo_notifications(repo)`. `disconnect_github` now sweeps every
  repo-level webhook it ever registered before deleting the token, so
  disconnecting never leaves an orphaned hook pointing at a dead
  integration.
- `handlers_webhook_events.py`: event identity resolution switched from
  `installation.id` (a GitHub-App-only payload field, gone entirely from
  a classic OAuth App's webhook deliveries) to `repository.full_name`,
  resolved against the new per-repo reverse index.
- Secrets: `github_app_slug` removed (no more App identity to display a
  slug for). `github_client_id`/`github_client_secret` re-scoped to mean
  the classic OAuth App's credentials, not the GitHub App's. Unchanged:
  `github_webhook_secret`, `github_encryption_key`.

### Why this release

Creating a new repo and having it usable immediately, with zero manual
"add this repo to the installation" step, was explicitly weighed against
keeping the GitHub App's tighter per-repository scoping — and the friction
of the installation picker was judged not worth it for this extension's
actual usage pattern. This was a deliberate, discussed trade-off (broader
account access, zero picker friction), not an oversight; see
`extensions/github-connector.md` §12.2 for the full reasoning.

### Tests
67/67 tests passing (all install-flow/repo/webhook tests rewritten for the
new connection model; +6 net new for per-repo notification toggles).
`imperal validate .`: 0 errors, 0 warnings, 1 informational note (unchanged,
no `@ext.on_install` hook).

### Deploy blocker
Not yet deployed. Requires registering a **new, separate classic OAuth App**
on github.com (Settings → Developer settings → **OAuth Apps**, NOT GitHub
Apps — a fresh registration, not a settings toggle on the old GitHub App),
with Authorization callback URL = this extension's
`ctx.webhook_url("oauth_callback")` value. Then save its Client ID/Client
Secret as `github_client_id`/`github_client_secret`. The old GitHub App
registration can be left alone or removed later — not urgent, not required
for this to work.

## v0.6.0 — 2026-07-23 — Full migration to user-to-server OAuth

### Changed (breaking, internal)

- **Every API call now authenticates as the real GitHub user, not the App's own bot identity.** Installation-token minting (App-level JWT signed with the App's private key) is removed from the codebase entirely — `get_installation_token` is gone, replaced by `get_user_token` which resolves a stored, encrypted, auto-refreshing user-to-server OAuth token.
- `install_callback` now reads a `code` query param (present once "Request user authorization (OAuth) during installation" is enabled in the GitHub App's settings) and exchanges it for a user access token + refresh token pair (`user_auth.exchange_code_for_token`), persisted encrypted (Fernet, new `github_encryption_key` secret) in a new `gh_user_tokens` store collection. Tokens auto-refresh ~5 minutes before their ~8h expiry; the refresh token itself rotates on every use (~6mo sliding window).
- Secrets: `github_app_id` / `github_app_private_key` removed. Added `github_client_id`, `github_client_secret`, `github_encryption_key`. `github_app_slug` / `github_webhook_secret` unchanged.
- `list_repositories` now reads from `/user/installations` + `/user/installations/{id}/repositories` (user-token-compatible) instead of `/installation/repositories` (installation-token-only).

### Added

- **`create_repository`** — create a new repo in your personal account or an org you belong to. This is the concrete capability an installation token could never provide (`POST /user/repos` hard-rejects installation tokens regardless of permissions) — the actual motivation for this migration.

### Why this release

`create_repository` was requested and turned out to be structurally impossible on the old installation-token-only model — a GitHub platform restriction, not a bug. Rather than bolt on a narrow OAuth carve-out for just that one tool, the whole extension was moved to user-to-server auth: same GitHub App, same per-repository scoping (GitHub docs confirm a user access token is the *intersection* of what the user picked at install time and what they personally can access — never broader), but no more artificial ceiling on which GitHub REST endpoints are reachable going forward.

### Tests
65/65 tests passing (62 existing, migrated off installation-token mocks onto a seeded user-token fixture, + 3 new for `create_repository`). `imperal validate .`: 0 errors, 0 warnings, 1 informational note (unchanged, no `@ext.on_install` hook).

### Deploy blocker
Not yet deployed. Requires from the GitHub App owner: (1) the App's OAuth **Client Secret** (Developer settings → GitHub Apps → your app → General → Client secrets), saved as the `github_client_secret` secret; (2) **"Request user authorization (OAuth) during installation"** enabled in the same settings page — without it GitHub's install redirect won't carry the `code` param `install_callback` now requires.

## v0.4.0 — 2026-07-21 — Pull request reviews, single-item lookup, labels/assignees/draft

### Added

- **`review_pull_request`** — the main gap closed this release. Submits a
  real GitHub PR review (`POST /pulls/{number}/reviews`) with a verdict —
  `APPROVE`, `REQUEST_CHANGES`, or `COMMENT` — distinct from
  `comment_on_issue_or_pr`'s plain issue-style comment: this shows up as an
  actual review with GitHub's own green/red badge on the PR. Validates that
  `REQUEST_CHANGES`/`COMMENT` carry a non-empty body before calling GitHub,
  so a caller gets an actionable message instead of GitHub's own 422.
- `get_pull_request` / `get_issue` — fetch one PR or issue in full by
  number (body, labels, assignees, `mergeable_state` for PRs) instead of
  paging through `list_pull_requests`/`list_issues` hoping the right one
  lands on the first page.
- `create_pull_request` / `create_issue` now accept `labels`, `assignees`,
  and (for PRs) `draft` — applied via a follow-up PATCH to the Issues API
  (GitHub's `POST /pulls` itself doesn't take labels/assignees). A failed
  label/assignee PATCH is logged as a warning, not a hard failure — the
  PR/issue itself is already created by that point.
- `merge_pull_request`'s preview now also surfaces `mergeable_state` and
  warns explicitly when it's `dirty`/`conflicting` (merge conflicts),
  `blocked` (a required check/review isn't satisfied), or `unstable`
  (non-required checks failing) — so `confirm=true` is never a blind leap
  on a PR that GitHub itself expects to reject.

### Why this release

Code review against the actual handlers (not the spec) turned up one real
semantic gap for an extension literally named "manage pull requests":
there was no way to approve, request changes, or leave a genuine PR review
— only a diff preview, merge, and close. Everything else here was cheap to
add once the same files were open: single-item lookup and labels/
assignees/draft round out `create_*`/`list_*` without materially growing
the surface area. Deliberately left for later (bigger lift, lower urgency):
workflow run rerun/cancel + job logs, atomic multi-file commits, `delete_file`.

### Tests
62/62 tests passing (55 existing + 7 new).

## v0.3.0 — 2026-07-20 — Sidebar-refresh fix, code search, releases, markdown README

### Fixed

- **Sidebar didn't auto-refresh after reconnecting GitHub in a separate tab.**
  Root cause: `install_callback` runs under the webhook's own pseudo-identity
  (`ctx.user.imperal_id == "__webhook__"`), and `ctx.extensions.emit(...)`
  publishes the panel-refresh event under whatever user_id the calling
  context carries — so the event went out as `"__webhook__"`, a session the
  real user's own panel is never subscribed to. `refresh="on_event:..."`
  therefore never fired for the actual user; only a manual panel reload
  picked up the freshly-connected installation.
  Fixed by rescoping the emit through an `ExtensionsClient` built for the
  real, resolved `imperal_id` (`storage._extensions_for`, the same rescoping
  trick already used for the store) instead of emitting through the
  webhook's own client. No SDK change needed. Covered by a new regression
  test (`test_install_callback_emits_event_scoped_to_real_user_not_webhook`).

### Added

- `search_code` — search for code inside a connected repository using
  GitHub's own code-search syntax (e.g. `TODO language:python`), scoped
  automatically to the repo you pass.
- `list_releases` — list a repository's releases/tags (name, tag, draft/
  prerelease flags, published date, release notes).
- README.md (and any `.md` file) now renders as formatted markdown in the
  center panel's file browser instead of a raw syntax-highlighted code
  block.

### Tests
55/55 tests passing (50 existing + 5 new).

## v0.2.1 — 2026-07-20 — Diff preview before merge

### Added

- `merge_pull_request`'s preview call (confirm=false) now fetches and shows
  the pull request's unified diff (`Accept: application/vnd.github.v3.diff`)
  as a syntax-highlighted code block before you're asked to confirm — so
  "irreversible" merges are no longer a blind confirmation. Truncated at
  6000 chars with a note to review the full diff on GitHub for larger PRs.
  Falls back gracefully (confirmation flow unaffected) if GitHub doesn't
  return a diff for any reason.

### Tests
49/49 tests passing (48 existing + 1 new for the diff preview).

## v0.2.0 — 2026-07-20 — Disconnect/switch account, live GitHub notifications

### Added

**Account management**
- `disconnect_github` — removes the stored installation record (own explicit
  two-step confirm flow, same pattern as merge/close/delete branch). GitHub's
  own App installation is untouched — this only makes Imperal forget it.
- Sidebar footer: "Switch account" (reopens GitHub's install/config page to
  connect a different account or org) and "Disconnect" buttons.

**Live notifications (real GitHub webhook events)**
- New `@ext.webhook("events")` endpoint — signed POST deliveries from GitHub
  (not to be confused with `install_callback`, the unsigned GET redirect from
  the install-page flow). Verifies `X-Hub-Signature-256` HMAC-SHA256 with a
  constant-time comparison before trusting anything.
- Notifies (`ctx.notify`) the right real user — resolved via a new
  installation_id -> imperal_id reverse index written on every successful
  install/reinstall — for: new issue opened, new PR opened, your review
  requested, PR merged, CI (`workflow_run`) failed, and pushes to the default
  branch.
- No webhook secret configured? Everything else keeps working unchanged;
  notifications are simply skipped (feature is fully optional, opt-in on the
  GitHub App's own settings page).

### Tests
48/48 tests passing (40 existing + 8 new for the webhook events handler).
`imperal validate .`: 0 errors, 0 warnings, 1 informational note (unchanged).

## v0.1.0 — 2026-07-19 — Initial build: install flow through CI/CD trigger (P0–P6)

### Added

**Install flow (P1)**
- `start_github_install` — mints a one-shot state token and redirects the
  user to GitHub's own App install screen.
- `install_callback` webhook — verifies GitHub's HMAC-SHA256 signature,
  resolves the one-shot state back to the real Imperal user, and stores the
  resulting installation record (`installation_id`, account, repository
  list). No GitHub token is ever stored — only the installation metadata.
- Sidebar panel (`panels.py`): connection status + repository list, with a
  "Connect GitHub" button when not yet connected.

**Read-only repo browsing (P2)**
- `list_repositories`, `get_file_contents`, `list_recent_commits`,
  `list_contributors` — all installation-token-scoped, all read-only.
- Center panel (`panels_browser.py`): file tree + code viewer for any
  connected repository at any path/ref.

**Read-only PR / issues / actions (P3)**
- `list_pull_requests`, `list_issues` (pull requests excluded — GitHub's
  issues endpoint returns both under the hood), `get_workflow_runs`.

**Write tools (P4)**
- `create_branch`, `create_or_update_file` (a single-file commit),
  `create_pull_request`, `create_issue`, `comment_on_issue_or_pr`. None of
  these touch or remove anything that already exists.

**Destructive tools, own confirm flow (P5)**
- `merge_pull_request`, `close_pull_request_or_issue`, `delete_branch` —
  each implements its own explicit two-step `confirm: bool` flow (first call
  previews and changes nothing; a second call with `confirm=true` executes).
  This does not depend on the platform's account-level confirmation gate,
  which defaults off and cannot be forced on by an extension — same pattern
  already proven in `wp-site-connector`'s `manage_plugin`.

**CI/CD trigger (P6)**
- `trigger_workflow_dispatch` — runs an existing GitHub Actions workflow
  that already declares a `workflow_dispatch` trigger. Doesn't write or
  modify any workflow, just runs what the user already configured — the
  "deploy from chat" path.

### Auth model
GitHub App (not OAuth App, not a personal access token): installation-scoped
access, short-lived tokens minted fresh per call via a JWT signed with the
App's own private key, nothing long-lived stored. See README.md "Why a
GitHub App" for the full reasoning.

### Tests
31/31 tests passing across install flow, P2–P6 tool handlers (including
both preview and confirmed states of every destructive tool). `imperal
validate .`: 0 errors, 0 warnings, 1 informational note (no `@ext.on_install`
lifecycle hook — not required).

### Not done yet (open, tracked in extensions/github-connector.md)
- Sidebar summary counts (open PR/issue totals at a glance) — currently
  repo list only.
- Per-user audit attribution — v1 acts as the App's own bot identity;
  actions show up in GitHub's audit log attributed to the App, not the
  specific Imperal user who triggered them.
- P0 (manual GitHub App registration on github.com) is a one-time manual
  step outside this codebase — required before any of the above can be
  exercised end-to-end against a real GitHub account.
