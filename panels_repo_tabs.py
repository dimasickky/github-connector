"""github-connector · modular tab renderers for repository center panel (SDK 6.18.1).

Provides specialized, deployer-safe DUI views for repository sections:
- Sticky navigation bar & enriched repository header (stats, language/visibility badges, fork alert)
- Pull requests list with author avatars, status badges, branch targets, and external links
- Issues list with author avatars, label summary, and comment counts
- Commits timeline audit trail with semantic color coding
- GitHub Actions workflow runs view with conclusion icons and badges
- Fork relationship, upstream sync controls, and downstream network forks
"""
from imperal_sdk import ui
import github_client


def render_nav_bar(repo: str, active_tab: str, ref: str = "") -> ui.Stack:
    """Sticky horizontal navigation bar for switching repository views."""
    tab = active_tab or "files"
    buttons = [
        ui.Button(
            "Files",
            icon="Folder",
            size="sm",
            variant="primary" if tab == "files" else "ghost",
            on_click=ui.Call("__panel__center", repo=repo, tab="files", ref=ref, path=""),
        ),
        ui.Button(
            "Pull Requests",
            icon="GitPullRequest",
            size="sm",
            variant="primary" if tab == "pulls" else "ghost",
            on_click=ui.Call("__panel__center", repo=repo, tab="pulls", ref=ref, path=""),
        ),
        ui.Button(
            "Issues",
            icon="CircleDot",
            size="sm",
            variant="primary" if tab == "issues" else "ghost",
            on_click=ui.Call("__panel__center", repo=repo, tab="issues", ref=ref, path=""),
        ),
        ui.Button(
            "Commits",
            icon="GitCommit",
            size="sm",
            variant="primary" if tab == "commits" else "ghost",
            on_click=ui.Call("__panel__center", repo=repo, tab="commits", ref=ref, path=""),
        ),
        ui.Button(
            "Actions",
            icon="PlayCircle",
            size="sm",
            variant="primary" if tab == "actions" else "ghost",
            on_click=ui.Call("__panel__center", repo=repo, tab="actions", ref=ref, path=""),
        ),
        ui.Button(
            "Forks",
            icon="GitFork",
            size="sm",
            variant="primary" if tab == "forks" else "ghost",
            on_click=ui.Call("__panel__center", repo=repo, tab="forks", ref=ref, path=""),
        ),
    ]
    return ui.Stack(direction="h", gap=1, wrap=True, sticky=True, children=buttons)


async def render_repo_header(ctx, token: str, owner: str, name: str) -> list:
    """Repository overview metadata, fork relation alert, and 4-column stats bar."""
    elements = []
    try:
        resp = await github_client.gh_get(ctx, token, f"/repos/{owner}/{name}")
        if resp.status_code == 200:
            r = resp.json()
            is_fork = r.get("fork", False)
            parent = r.get("parent") or {}
            parent_full = parent.get("full_name", "")
            if is_fork and parent_full:
                elements.append(
                    ui.Alert(
                        title="Forked Repository",
                        message=f"Forked from {parent_full}",
                        type="info",
                    )
                )

            desc = (r.get("description") or "").strip()
            badges = []
            if r.get("private"):
                badges.append(ui.Badge(label="Private", color="gray"))
            elif "private" in r:
                badges.append(ui.Badge(label="Public", color="green"))
            if r.get("language"):
                badges.append(ui.Badge(label=r["language"], color="blue"))
            license_name = (r.get("license") or {}).get("spdx_id")
            if license_name and license_name != "NOASSERTION":
                badges.append(ui.Badge(label=license_name, color="purple"))
            html_url = r.get("html_url", "")
            if html_url:
                badges.append(ui.Link(label="Open on GitHub", href=html_url))

            if desc or badges:
                meta_rows = []
                if desc:
                    meta_rows.append(ui.Text(desc, variant="caption"))
                if badges:
                    meta_rows.append(ui.Stack(direction="h", gap=2, align="center", wrap=True, children=badges))
                elements.append(ui.Stack(direction="v", gap=1, children=meta_rows))

            stats = ui.Stats([
                ui.Stat(
                    label="Stars",
                    value=r.get("stargazers_count", 0),
                    icon="Star",
                    color="yellow" if r.get("stargazers_count", 0) > 0 else "gray",
                ),
                ui.Stat(
                    label="Forks",
                    value=r.get("forks_count", 0),
                    icon="GitFork",
                    color="purple" if r.get("forks_count", 0) > 0 else "gray",
                ),
                ui.Stat(
                    label="Open Issues",
                    value=r.get("open_issues_count", 0),
                    icon="CircleDot",
                    color="red" if r.get("open_issues_count", 0) > 0 else "gray",
                ),
                ui.Stat(
                    label="Branch",
                    value=r.get("default_branch", "main"),
                    icon="GitBranch",
                    color="blue",
                ),
            ], columns=4)
            elements.append(stats)
    except Exception:
        pass
    return elements


async def render_pulls_tab(ctx, token: str, owner: str, name: str, repo: str):
    """Render repository Pull Requests list."""
    try:
        resp = await github_client.gh_get(
            ctx, token, f"/repos/{owner}/{name}/pulls",
            params={"state": "open", "per_page": 30},
        )
        if resp.status_code != 200:
            return ui.Alert(
                title="Error Loading Pull Requests",
                message=github_client.gh_error_message(resp.status_code),
                type="error",
            )
        pulls = resp.json()
        if not pulls:
            return ui.Empty(message="No open pull requests found.", icon="GitPullRequest")

        items = []
        for pr in pulls:
            number = pr.get("number", 0)
            title = pr.get("title", "")
            author = (pr.get("user") or {}).get("login", "unknown")
            head = (pr.get("head") or {}).get("ref", "")
            base = (pr.get("base") or {}).get("ref", "")
            is_draft = pr.get("draft", False)
            created = (pr.get("created_at") or "")[:10]
            labels = [lb.get("name", "") for lb in (pr.get("labels") or []) if lb.get("name")]

            badge = ui.Badge(label="draft", color="gray") if is_draft else ui.Badge(label="open", color="green")
            sub_parts = [f"#{number} by {author}", f"{head} → {base}"]
            if labels:
                sub_parts.append(", ".join(labels[:3]))
            subtitle = " · ".join(sub_parts)
            url = pr.get("html_url", "")
            actions = [{"icon": "ExternalLink", "on_click": ui.Open(url)}] if url else None

            items.append(
                ui.ListItem(
                    id=str(number),
                    title=f"#{number} {title}",
                    subtitle=subtitle,
                    meta=created,
                    badge=badge,
                    avatar=ui.Avatar(fallback=author[:1].upper()),
                    icon="GitPullRequest",
                    actions=actions,
                )
            )
        return ui.List(items=items, searchable=True)
    except Exception as e:
        return ui.Alert(title="Error", message=str(e), type="error")


async def render_issues_tab(ctx, token: str, owner: str, name: str, repo: str):
    """Render repository Issues list (filtering out pull requests)."""
    try:
        resp = await github_client.gh_get(
            ctx, token, f"/repos/{owner}/{name}/issues",
            params={"state": "open", "per_page": 30},
        )
        if resp.status_code != 200:
            return ui.Alert(
                title="Error Loading Issues",
                message=github_client.gh_error_message(resp.status_code),
                type="error",
            )
        raw_issues = resp.json()
        issues = [i for i in raw_issues if "pull_request" not in i]
        if not issues:
            return ui.Empty(message="No open issues found.", icon="CircleDot")

        items = []
        for issue in issues:
            number = issue.get("number", 0)
            title = issue.get("title", "")
            author = (issue.get("user") or {}).get("login", "unknown")
            comments = issue.get("comments", 0)
            created = (issue.get("created_at") or "")[:10]
            labels = [lb.get("name", "") for lb in (issue.get("labels") or []) if lb.get("name")]

            sub_parts = [f"#{number} opened by {author}", f"{comments} comment(s)"]
            if labels:
                sub_parts.append(", ".join(labels[:3]))
            subtitle = " · ".join(sub_parts)
            badge = ui.Badge(label="open", color="green")
            url = issue.get("html_url", "")
            actions = [{"icon": "ExternalLink", "on_click": ui.Open(url)}] if url else None

            items.append(
                ui.ListItem(
                    id=str(number),
                    title=f"#{number} {title}",
                    subtitle=subtitle,
                    meta=created,
                    badge=badge,
                    avatar=ui.Avatar(fallback=author[:1].upper()),
                    icon="CircleDot",
                    actions=actions,
                )
            )
        return ui.List(items=items, searchable=True)
    except Exception as e:
        return ui.Alert(title="Error", message=str(e), type="error")


async def render_commits_tab(ctx, token: str, owner: str, name: str, repo: str, ref: str = ""):
    """Render repository commit history as an audit trail Timeline."""
    try:
        params = {"per_page": 25}
        if ref:
            params["sha"] = ref
        resp = await github_client.gh_get(ctx, token, f"/repos/{owner}/{name}/commits", params=params)
        if resp.status_code != 200:
            return ui.Alert(
                title="Error Loading Commits",
                message=github_client.gh_error_message(resp.status_code),
                type="error",
            )
        commits = resp.json()
        if not commits:
            return ui.Empty(message="No commits found on this branch.", icon="GitCommit")

        timeline_items = []
        for c in commits:
            commit_info = c.get("commit", {}) or {}
            msg = (commit_info.get("message") or "").splitlines()[0]
            author = (commit_info.get("author") or {}).get("name") or (c.get("author") or {}).get("login") or "unknown"
            date = (commit_info.get("author") or {}).get("date", "")[:10]
            sha_short = (c.get("sha") or "")[:7]
            low = msg.lower()
            color = "green" if low.startswith(("release", "feat")) else (
                "amber" if low.startswith(("fix", "hotfix")) else "blue"
            )

            timeline_items.append({
                "title": f"[{sha_short}] {msg}",
                "description": f"Committed by {author}",
                "time": date,
                "icon": "GitCommit",
                "color": color,
            })
        return ui.Timeline(items=timeline_items)
    except Exception as e:
        return ui.Alert(title="Error", message=str(e), type="error")


async def render_actions_tab(ctx, token: str, owner: str, name: str, repo: str):
    """Render GitHub Actions workflow runs list."""
    try:
        resp = await github_client.gh_get(ctx, token, f"/repos/{owner}/{name}/actions/runs", params={"per_page": 20})
        if resp.status_code != 200:
            return ui.Alert(
                title="Error Loading Actions",
                message=github_client.gh_error_message(resp.status_code),
                type="error",
            )
        runs = resp.json().get("workflow_runs", [])
        if not runs:
            return ui.Empty(message="No workflow runs found.", icon="PlayCircle")

        items = []
        for r in runs:
            run_num = r.get("run_number", 0)
            wf_name = r.get("name", "Workflow")
            status = r.get("status", "")
            conclusion = r.get("conclusion") or status
            branch = r.get("head_branch", "")
            event = r.get("event", "")
            created = (r.get("created_at") or "")[:10]
            url = r.get("html_url", "")

            if conclusion == "success":
                color, icon = "green", "CheckCircle2"
            elif conclusion in ("failure", "timed_out"):
                color, icon = "red", "XCircle"
            elif conclusion == "cancelled":
                color, icon = "gray", "MinusCircle"
            else:
                color, icon = "yellow", "PlayCircle"

            badge = ui.Badge(label=conclusion, color=color)
            subtitle = f"#{run_num} on '{branch}' via {event} · status: {status}"
            actions = [{"icon": "ExternalLink", "on_click": ui.Open(url)}] if url else None

            items.append(
                ui.ListItem(
                    id=str(r.get("id", run_num)),
                    title=wf_name,
                    subtitle=subtitle,
                    meta=created,
                    badge=badge,
                    icon=icon,
                    actions=actions,
                )
            )
        return ui.List(items=items, searchable=True)
    except Exception as e:
        return ui.Alert(title="Error", message=str(e), type="error")


async def render_forks_tab(ctx, token: str, owner: str, name: str, repo: str):
    """Render Fork relationship, upstream sync controls and downstream forks."""
    try:
        repo_resp = await github_client.gh_get(ctx, token, f"/repos/{owner}/{name}")
        parent_card = None
        if repo_resp.status_code == 200:
            repo_data = repo_resp.json()
            if repo_data.get("fork") and repo_data.get("parent"):
                parent_info = repo_data["parent"]
                parent_full = parent_info.get("full_name", "")
                parent_default = parent_info.get("default_branch", "main")
                sync_button = ui.Button(
                    "Sync Fork with Upstream",
                    icon="GitFork",
                    variant="primary",
                    size="sm",
                    on_click=ui.Call("sync_fork", repo=repo),
                )
                parent_card = ui.Card(
                    title="Upstream Repository",
                    subtitle=f"Forked from {parent_full}",
                    content=ui.Stack([
                        ui.Text(f"Track upstream changes from {parent_full}:{parent_default}", variant="caption"),
                        sync_button,
                    ], gap=2),
                )

        forks_resp = await github_client.gh_get(ctx, token, f"/repos/{owner}/{name}/forks", params={"per_page": 20})
        forks_list = None
        if forks_resp.status_code == 200:
            forks = forks_resp.json()
            if forks:
                fork_items = []
                for f in forks:
                    fork_full = f.get("full_name", "")
                    fork_owner = (f.get("owner") or {}).get("login", "")
                    stars = f.get("stargazers_count", 0)
                    url = f.get("html_url", "")
                    actions = [{"icon": "ExternalLink", "on_click": ui.Open(url)}] if url else None

                    fork_items.append(
                        ui.ListItem(
                            id=fork_full,
                            title=fork_full,
                            subtitle=f"Owner: {fork_owner}",
                            meta=f"★ {stars}",
                            avatar=ui.Avatar(fallback=(fork_owner[:1].upper() if fork_owner else "F")),
                            icon="GitFork",
                            actions=actions,
                        )
                    )
                forks_list = ui.List(items=fork_items, searchable=len(fork_items) > 5)
            else:
                forks_list = ui.Empty(message="No downstream forks yet.", icon="GitFork")

        cards = []
        if parent_card:
            cards.append(parent_card)
        if forks_list:
            cards.append(forks_list)
        return ui.Stack(children=cards, gap=3)
    except Exception as e:
        return ui.Alert(title="Error", message=str(e), type="error")
