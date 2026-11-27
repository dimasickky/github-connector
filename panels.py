"""github-connector · sidebar panel — connection status + live repo list.

Per extensions/github-connector.md §12.2 (2026-07-23 second pivot: GitHub
App -> classic OAuth App): there is no more cached "repositories this
installation covers" list (that only existed because a GitHub App installation
carries a fixed repository_selection). A classic OAuth token can reach
anything the account can reach, decided live by GitHub on every call — so the
sidebar now fetches the same `GET /user/repos` list handlers_repos.py's
`list_repositories` tool uses, instead of reading a cached `repositories[]`
field off the old installation record.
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
        children = [ui.Empty(message="No GitHub account connected yet.")]
        if authorize_url:
            children.append(ui.Button(
                "Connect GitHub", icon="Github", variant="primary",
                on_click=ui.Open(authorize_url),
            ))
        else:
            children.append(ui.Text(
                "GitHub OAuth App configuration is incomplete. Contact the extension developer."
            ))
        return ui.Stack(gap=3, children=children)

    account = connection.get("account_login", "")

    header = ui.Stack(direction="h", gap=2, children=[
        ui.Badge(color="green"),
        ui.Text(f"Connected as {account}" if account else "Connected"),
    ])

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
            repo_list = ui.Empty(message="No repositories found for this account.")
        else:
            forks_count = sum(1 for r in repos if r.get("fork"))
            if forks_count > 0:
                stats_bar = ui.Stats([
                    ui.Stat(label="Repositories", value=len(repos), icon="GitBranch", color="blue"),
                    ui.Stat(label="Forks", value=forks_count, icon="GitFork", color="purple"),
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
                subtitle = r.get("description") or (" · ".join(meta_parts) if meta_parts else "")

                items.append(
                    ui.ListItem(
                        id=r["full_name"],
                        title=r["full_name"],
                        subtitle=subtitle,
                        badge=badge,
                        icon="GitFork" if is_fork else "GitBranch",
                        on_click=ui.Call("__panel__center", view="", repo=r["full_name"], tab="files"),
                    )
                )

            repo_list = ui.List(
                items=items,
                searchable=True,
                search_placeholder="Filter repositories…",
                page_size=20 if len(items) > 20 else 0,
            )

    # Disconnect is destructive so it goes through disconnect_github's own
    # confirm=true two-step (KAV confirmation card fires for the panel click
    # too, since action_type="destructive" on that chat.function) — same
    # pattern the pre-pivot panel used.
    disconnect_btn = ui.Button(
        "Disconnect", icon="Unlink", variant="ghost", size="sm",
        on_click=ui.Call("disconnect_github", confirm=True),
    )

    children = [header, ui.Divider()]
    if stats_bar:
        children.append(stats_bar)
    children.extend([repo_list, ui.Divider(), disconnect_btn])
    return ui.Stack(gap=3, children=children)
