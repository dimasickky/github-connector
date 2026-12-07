"""github-connector · sidebar panel — connection status + live repo list (SDK 6.18.1).

Polished, deployer-safe DUI layout:
- Disconnected state: Empty prompt + primary OAuth Connect button + quick feature guide.
- Connected state: sticky account header (Avatar + status Badge + Refresh button),
  repository summary Stats, searchable repository list with language/stars meta and
  external GitHub quick-open action, and Disconnect footer control.
"""
from imperal_sdk import ui

from app import ext
import auth
import storage
import github_client
import handlers_repos


@ext.panel(
    "sidebar",
    slot="left",
    title="GitHub",
    default_width=280,
    min_width=200,
    max_width=400,
    stale_while_revalidate=True,
    cache_ttl=60,
    refresh="on_event:github-connector.install_connected,github-connector.install_disconnected",
)
async def sidebar(ctx, **kwargs):
    connection = await storage.get_connection(ctx)

    if not connection:
        authorize_url = await auth.create_authorize_url(ctx)
        children = [
            ui.Empty(
                message="Connect GitHub to browse repos, PRs, issues, commits, and CI runs.",
                icon="Github",
            )
        ]
        if authorize_url:
            children.append(ui.Button(
                "Connect GitHub", icon="Github", variant="primary",
                on_click=ui.Open(authorize_url),
            ))
            children.append(ui.Card(
                title="What unlocks after connecting",
                content=ui.Stack([
                    ui.Text("• Browse files, Markdown & syntax-highlighted code", variant="caption"),
                    ui.Text("• Track Pull Requests, Issues & GitHub Actions", variant="caption"),
                    ui.Text("• Inspect commit timelines & sync forks", variant="caption"),
                ], gap=1),
            ))
        else:
            children.append(ui.Text(
                "GitHub OAuth App configuration is incomplete. Contact the extension developer."
            ))
        return ui.Stack(gap=3, children=children)

    account = connection.get("account_login", "")
    avatar_char = (account[:1].upper() if account else "G")

    header = ui.Stack(
        direction="h",
        gap=2,
        align="center",
        justify="between",
        sticky=True,
        children=[
            ui.Stack(
                direction="h",
                gap=2,
                align="center",
                children=[
                    ui.Avatar(fallback=avatar_char),
                    ui.Stack(
                        direction="v",
                        gap=0,
                        children=[
                            ui.Text(account or "GitHub", variant="subheading"),
                            ui.Badge(label="Connected", color="green"),
                        ],
                    ),
                ],
            ),
            ui.Button(
                "",
                icon="RefreshCw",
                variant="ghost",
                size="sm",
                on_click=ui.Call("__panel__sidebar"),
            ),
        ],
    )

    token, err = await handlers_repos._get_token(ctx)
    if err:
        return ui.Stack(gap=3, children=[
            header,
            ui.Alert(title="Connection Error", message=err.error or "Could not reach GitHub.", type="error"),
            ui.Button("Try again", icon="RotateCcw", variant="secondary", size="sm",
                      on_click=ui.Call("__panel__sidebar")),
        ])

    resp = await github_client.gh_get(ctx, token, "/user/repos", {
        "per_page": 100, "affiliation": "owner,collaborator,organization_member", "sort": "updated",
    })
    stats_bar = None
    if resp.status_code != 200:
        repo_list = ui.Stack([
            ui.Alert(title="Sync Error", message=github_client.gh_error_message(resp.status_code), type="error"),
            ui.Button("Try again", icon="RotateCcw", variant="secondary", size="sm",
                      on_click=ui.Call("__panel__sidebar")),
        ], gap=2)
    else:
        repos = resp.json()
        if not repos:
            repo_list = ui.Empty(message="No repositories found for this account.", icon="GitBranch")
        else:
            forks_count = sum(1 for r in repos if r.get("fork"))
            private_count = sum(1 for r in repos if r.get("private"))
            if forks_count > 0:
                stats_bar = ui.Stats([
                    ui.Stat(label="Repositories", value=len(repos), icon="GitBranch", color="blue"),
                    ui.Stat(label="Forks", value=forks_count, icon="GitFork", color="purple"),
                ], columns=2)
            elif private_count > 0:
                stats_bar = ui.Stats([
                    ui.Stat(label="Repositories", value=len(repos), icon="GitBranch", color="blue"),
                    ui.Stat(label="Private", value=private_count, icon="Lock", color="gray"),
                ], columns=2)
            else:
                stats_bar = ui.Stats([
                    ui.Stat(label="Repositories", value=len(repos), icon="GitBranch", color="blue"),
                    ui.Stat(label="Account", value=account or "Connected", icon="User", color="green"),
                ], columns=2)

            items = []
            for r in repos:
                is_fork = r.get("fork", False)
                badge = None
                if is_fork:
                    badge = ui.Badge(label="fork", color="purple")
                elif r.get("private"):
                    badge = ui.Badge(label="private", color="gray")

                meta_parts = []
                if r.get("language"):
                    meta_parts.append(r["language"])
                if r.get("stargazers_count"):
                    meta_parts.append(f"★ {r['stargazers_count']}")
                subtitle = (r.get("description") or "").strip()[:90]
                if not subtitle and meta_parts:
                    subtitle = " · ".join(meta_parts)
                meta_text = " · ".join(meta_parts) if (r.get("description") and meta_parts) else (
                    f"★ {r['stargazers_count']}" if r.get("stargazers_count") else (r.get("language") or "")
                )

                html_url = r.get("html_url", "")
                actions = [{"icon": "ExternalLink", "on_click": ui.Open(html_url)}] if html_url else None

                items.append(
                    ui.ListItem(
                        id=r["full_name"],
                        title=r["full_name"],
                        subtitle=subtitle,
                        meta=meta_text,
                        badge=badge,
                        icon="GitFork" if is_fork else ("Lock" if r.get("private") else "GitBranch"),
                        actions=actions,
                        on_click=ui.Call("__panel__center", view="", repo=r["full_name"], tab="files"),
                    )
                )

            repo_list = ui.List(
                items=items,
                searchable=True,
                page_size=20 if len(items) > 20 else 0,
            )

    disconnect_btn = ui.Button(
        "Disconnect", icon="Unlink", variant="ghost", size="sm",
        on_click=ui.Call("disconnect_github", confirm=True),
    )

    children = [header, ui.Divider()]
    if stats_bar:
        children.append(stats_bar)
    children.extend([repo_list, ui.Divider(), disconnect_btn])
    return ui.Stack(gap=3, children=children)
