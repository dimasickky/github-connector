"""github-connector · center panel — repo file browser + code viewer.

P2 & Advanced UI scope: rich multi-tab interface for repository browsing.
Tabs supported:
- 'files' / 'code': directory and file viewer with syntax highlighting and commit history
- 'pulls': list pull requests with state badges, author, branches, and review button
- 'issues': list repository issues with labels, comments count, and author
- 'actions': recent CI/CD workflow runs with status indicators
- 'commits': chronological commit history audit trail (Timeline)
- 'forks': upstream tracking, sync status, and downstream network forks
"""
import base64
from imperal_sdk import ui

from app import ext
import github_client
import handlers_repos
from panels_repo_tabs import (
    render_nav_bar,
    render_repo_header,
    render_pulls_tab,
    render_issues_tab,
    render_actions_tab,
    render_commits_tab,
    render_forks_tab,
)


@ext.panel("center", slot="center", center_overlay=True, title="GitHub Connector")
async def center(ctx, repo="", path="", ref="", tab="files", **kwargs):
    if not repo:
        return ui.Empty(message="Select a repository from the list to browse its files.")

    token, err = await handlers_repos._get_token(ctx)
    if err:
        return ui.Alert(message=err.error or "Could not reach GitHub.", type="error")

    owner, name = handlers_repos._split_repo(repo)
    active_tab = tab if tab in ("pulls", "issues", "actions", "commits", "forks") else "files"

    nav = render_nav_bar(repo=repo, active_tab=active_tab, ref=ref)

    # If user selected a specialized tab (PRs, Issues, Actions, Commits, Forks)
    if active_tab == "pulls":
        header = await render_repo_header(ctx, token, owner, name)
        content = await render_pulls_tab(ctx, token, owner, name, repo)
        children = [nav]
        if header:
            children.extend(header)
        children.append(content)
        return ui.Page(title=repo, subtitle=f"Pull Requests · {ref or 'default'}", children=children)

    if active_tab == "issues":
        header = await render_repo_header(ctx, token, owner, name)
        content = await render_issues_tab(ctx, token, owner, name, repo)
        children = [nav]
        if header:
            children.extend(header)
        children.append(content)
        return ui.Page(title=repo, subtitle=f"Issues · {ref or 'default'}", children=children)

    if active_tab == "actions":
        header = await render_repo_header(ctx, token, owner, name)
        content = await render_actions_tab(ctx, token, owner, name, repo)
        children = [nav]
        if header:
            children.extend(header)
        children.append(content)
        return ui.Page(title=repo, subtitle=f"Actions · {ref or 'default'}", children=children)

    if active_tab == "commits":
        header = await render_repo_header(ctx, token, owner, name)
        content = await render_commits_tab(ctx, token, owner, name, repo, ref=ref)
        children = [nav]
        if header:
            children.extend(header)
        children.append(content)
        return ui.Page(title=repo, subtitle=f"Commits · {ref or 'default'}", children=children)

    if active_tab == "forks":
        header = await render_repo_header(ctx, token, owner, name)
        content = await render_forks_tab(ctx, token, owner, name, repo)
        children = [nav]
        if header:
            children.extend(header)
        children.append(content)
        return ui.Page(title=repo, subtitle=f"Forks & Upstream · {ref or 'default'}", children=children)

    # ── Files / Code Tab (default) ──────────────────────────────────────────
    q = {"ref": ref} if ref else None
    resp = await github_client.gh_get(ctx, token, f"/repos/{owner}/{name}/contents/{path}", params=q)

    if resp.status_code == 404:
        return ui.Alert(message=f"Path not found: {path or '/'}", type="error")
    if resp.status_code >= 400:
        return ui.Alert(message=github_client.gh_error_message(resp.status_code), type="error")

    data = resp.json()

    breadcrumb = _breadcrumb(repo, path, ref)
    back_bar = _back_bar(repo, path, ref)

    if isinstance(data, list):
        # Directory listing with file size metadata and search for large dirs.
        def _fmt_size(n) -> str:
            if not isinstance(n, (int, float)) or n <= 0:
                return ""
            for unit in ("B", "KB", "MB"):
                if n < 1024:
                    return f"{n:.0f} {unit}"
                n /= 1024
            return f"{n:.1f} GB"

        items = [
            ui.ListItem(
                id=entry["path"],
                title=entry["name"] + ("/" if entry["type"] == "dir" else ""),
                meta="" if entry["type"] == "dir" else _fmt_size(entry.get("size", 0)),
                icon="Folder" if entry["type"] == "dir" else "FileCode",
                on_click=ui.Call("__panel__center", repo=repo, path=entry["path"], ref=ref, tab="files"),
            )
            for entry in sorted(data, key=lambda e: (e["type"] != "dir", e["name"]))
        ]
        body = ui.List(items=items, searchable=len(items) > 10) if items else ui.Empty(message="This directory is empty.")

        children = [nav]
        if not path:
            header = await render_repo_header(ctx, token, owner, name)
            if header:
                children.extend(header)

        if back_bar:
            children.append(back_bar)
        children.extend([breadcrumb, body])
        return ui.Page(title=repo, subtitle=path or "/", children=children)

    # Single file view.
    content = ""
    if data.get("encoding") == "base64" and data.get("content"):
        try:
            content = base64.b64decode(data["content"]).decode("utf-8", errors="replace")
        except Exception:
            content = "(binary file — cannot display)"
    filename = data.get("name", "")
    if filename.lower().endswith((".md", ".markdown")):
        body_node = ui.Markdown(content=content)
    else:
        language = github_client.guess_language(filename)
        body_node = ui.Code(content=content, language=language, line_numbers=True)

    last_modified_bar = await _last_modified_bar(ctx, token, owner, name, path, ref)

    file_children = [nav]
    if back_bar:
        file_children.append(back_bar)
    file_children.append(breadcrumb)
    if last_modified_bar:
        file_children.append(last_modified_bar)
    file_children.append(body_node)
    return ui.Page(title=data.get("name", path), subtitle=repo, children=file_children)


async def _last_modified_bar(ctx, token: str, owner: str, name: str, path: str, ref: str):
    """One extra GitHub call, scoped ONLY to the single-file view (never the
    directory listing — N files in a dir would mean N extra API calls per
    render, which panel-troubleshooting/performance guidance explicitly
    warns against). Reuses the exact same
    GET /repos/{owner}/{repo}/commits?path=...&per_page=1 endpoint
    handlers_repos.list_recent_commits already calls for the chat tool, so
    behavior (and rate-limit cost) is identical to something we already ship.

    Best-effort: any non-2xx or empty result silently omits the bar instead
    of failing the whole file view — this is decoration, not the file's
    actual content.
    """
    q = {"path": path, "per_page": 1}
    if ref:
        q["sha"] = ref
    try:
        resp = await github_client.gh_get(ctx, token, f"/repos/{owner}/{name}/commits", q)
    except Exception:
        return None
    if resp.status_code != 200:
        return None
    commits = resp.json()
    if not isinstance(commits, list) or not commits:
        return None
    c = commits[0]
    commit_info = c.get("commit", {}) or {}
    author_name = (commit_info.get("author", {}) or {}).get("name", "") \
        or (c.get("author") or {}).get("login", "") or "unknown"
    date = (commit_info.get("author", {}) or {}).get("date", "")
    message = (commit_info.get("message", "") or "").splitlines()[0][:120]
    commit_url = c.get("html_url", "")

    items = [
        {"key": "Last changed", "value": date or "unknown"},
        {"key": "Author", "value": author_name},
        {"key": "Message", "value": message or "(no message)"},
    ]
    children = [ui.KeyValue(items=items, columns=3)]
    if commit_url:
        children.append(ui.Link(label=f"View commit {c.get('sha', '')[:7]}", href=commit_url))
    return ui.Stack(direction="v", gap=1, children=children)


def _back_bar(repo: str, path: str, ref: str):
    """Explicit 'Back' button one directory level up — the breadcrumb alone
    isn't a strong enough affordance (users look for a dedicated back
    control), matching the ui.Button("Back", icon="ArrowLeft", ...) pattern
    already used by sql-db/panels_editor.py and notes/panels.py. Hidden at
    the repo root — there is nowhere higher to go."""
    if not path:
        return None
    parent = path.rsplit("/", 1)[0] if "/" in path else ""
    parent_label = parent.rsplit("/", 1)[-1] if parent else repo
    return ui.BackButton(to=parent_label,
                         on_click=ui.Call("__panel__center", repo=repo, path=parent, ref=ref))


def _breadcrumb(repo: str, path: str, ref: str):
    parts = [p for p in path.split("/") if p]
    crumbs = [ui.Button(repo, variant="ghost", size="sm",
                        on_click=ui.Call("__panel__center", repo=repo, path="", ref=ref))]
    accum = ""
    for part in parts:
        accum = f"{accum}/{part}" if accum else part
        crumbs.append(ui.Text("/", variant="caption"))
        crumbs.append(ui.Button(part, variant="ghost", size="sm",
                                on_click=ui.Call("__panel__center", repo=repo, path=accum, ref=ref)))
    return ui.Stack(direction="h", gap=1, align="center", wrap=True, children=crumbs)
