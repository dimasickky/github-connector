"""github-connector · modular tab renderers for repository center panel.

Provides specialized views for repository sections using imperal-sdk UI primitives:
- Navigation bar & repository header with stats
- Pull requests list with status badges and branch targets
- Issues list with comment counts and author information
- Commits timeline audit trail
- GitHub Actions workflow runs view
- Fork relationship and upstream sync view
"""
from imperal_sdk import ui
import github_client


def render_nav_bar(repo: str, active_tab: str, ref: str = "") -> ui.Stack:
    """Horizontal navigation bar for switching repository views."""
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
    return ui.Stack(direction="h", gap=1, children=buttons)


async def render_repo_header(ctx, token: str, owner: str, name: str) -> list:
    """Repository stats bar and fork relation alert."""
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
                        variant="info",
                    )
                )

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
                variant="error",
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

            badge = ui.Badge(label="draft", color="gray") if is_draft else ui.Badge(label="open", color="green")
            subtitle = f"#{number} by {author} · {head} → {base}"
            url = pr.get("html_url", "")
            actions = [{"icon": "ExternalLink", "on_click": ui.Open(url)}] if url else None

            items.append(
                ui.ListItem(
                    id=str(number),
                    title=f"#{number} {title}",
                    subtitle=subtitle,
                    badge=badge,
                    icon="GitPullRequest",
                    actions=actions,
                )
            )
        return ui.List(items=items, searchable=True, search_placeholder="Filter pull requests…")
    except Exception as e:
        return ui.Alert(title="Error", message=str(e), variant="error")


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
                variant="error",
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

            subtitle = f"#{number} opened by {author} · {comments} comment(s)"
            badge = ui.Badge(label="open", color="green")
            url = issue.get("html_url", "")
            actions = [{"icon": "ExternalLink", "on_click": ui.Open(url)}] if url else None

            items.append(
                ui.ListItem(
                    id=str(number),
                    title=f"#{number} {title}",
                    subtitle=subtitle,
                    badge=badge,
                    icon="CircleDot",
                    actions=actions,
                )
            )
        return ui.List(items=items, searchable=True, search_placeholder="Filter issues…")
    except Exception as e:
        return ui.Alert(title="Error", message=str(e), variant="error")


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
                variant="error",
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

            timeline_items.append({
                "title": f"[{sha_short}] {msg}",
                "description": f"Committed by {author}",
                "time": date,
                "icon": "GitCommit",
                "color": "blue",
            })
        return ui.Timeline(items=timeline_items)
    except Exception as e:
        return ui.Alert(title="Error", message=str(e), variant="error")


async def render_actions_tab(ctx, token: str, owner: str, name: str, repo: str):
    """Render GitHub Actions workflow runs list."""
    try:
        resp = await github_client.gh_get(ctx, token, f"/repos/{owner}/{name}/actions/runs", params={"per_page": 20})
        if resp.status_code != 200:
            return ui.Alert(
                title="Error Loading Actions",
                message=github_client.gh_error_message(resp.status_code),
                variant="error",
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
            url = r.get("html_url", "")

            color = "green" if conclusion == "success" else ("red" if conclusion == "failure" else "yellow")
            badge = ui.Badge(label=conclusion, color=color)
            subtitle = f"#{run_num} on '{branch}' via {event} · status: {status}"
            actions = [{"icon": "ExternalLink", "on_click": ui.Open(url)}] if url else None

            items.append(
                ui.ListItem(
                    id=str(r.get("id", run_num)),
                    title=wf_name,
                    subtitle=subtitle,
                    badge=badge,
                    icon="PlayCircle",
                    actions=actions,
                )
            )
        return ui.List(items=items, searchable=True, search_placeholder="Filter workflow runs…")
    except Exception as e:
        return ui.Alert(title="Error", message=str(e), variant="error")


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
                        ui.Text(f"Track upstream changes from {parent_full}:{parent_default}"),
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
                            subtitle=f"Owner: {fork_owner} · ★ {stars}",
                            icon="GitFork",
                            actions=actions,
                        )
                    )
                forks_list = ui.List(items=fork_items, title="Network Forks")
            else:
                forks_list = ui.Empty(message="No downstream forks yet.", icon="GitFork")

        cards = []
        if parent_card:
            cards.append(parent_card)
        if forks_list:
            cards.append(forks_list)
        return ui.Stack(children=cards, gap=3)
    except Exception as e:
        return ui.Alert(title="Error", message=str(e), variant="error")
