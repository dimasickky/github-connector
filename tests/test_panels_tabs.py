"""Tests for the expanded multi-tab center panel and rich UI components
(panels_repo_tabs.py, panels_browser.py, and panels.py).

Covers:
- Navigation bar between repository sections (Files, PRs, Issues, Actions, Commits, Forks)
- Repository header with Stats (Stars, Forks, Issues, Branch) and Fork alert
- Pull requests tab with List, ListItem, and Badge
- Issues tab with List, ListItem, and Badge
- GitHub Actions workflow runs tab with conclusion badges
- Commits tab with Timeline visualization
- Forks management tab with fork creation card and fork list
- Sidebar fork statistics and badge indicators
"""
import pytest
from imperal_sdk.testing import MockContext

import panels
import panels_browser
from tests.conftest import seed_user_token, seed_connection


async def _seeded_ctx(user_id="user-1"):
    ctx = MockContext(user_id=user_id)
    await seed_user_token(ctx)
    await seed_connection(ctx, "octocat")
    return ctx


def _find_nodes(node_dict: dict, node_type: str) -> list[dict]:
    """Helper to recursively find all nodes of a given type in a UI tree."""
    found = []
    if not isinstance(node_dict, dict):
        return found
    if node_dict.get("type") == node_type:
        found.append(node_dict)
    props = node_dict.get("props", {})
    children = props.get("children", [])
    if isinstance(children, list):
        for child in children:
            if isinstance(child, dict):
                found.extend(_find_nodes(child, node_type))
    content = props.get("content")
    if isinstance(content, dict):
        found.extend(_find_nodes(content, node_type))
    items = props.get("items", [])
    if isinstance(items, list):
        for item in items:
            if isinstance(item, dict):
                found.extend(_find_nodes(item, node_type))
    return found


@pytest.mark.asyncio
async def test_center_panel_nav_bar():
    ctx = await _seeded_ctx()
    ctx.http.mock_get(
        "/repos/octocat/hello-world/contents/",
        [{"name": "README.md", "path": "README.md", "type": "file"}],
    )
    result = await panels_browser.center(ctx, repo="octocat/hello-world", tab="files")
    payload = result.to_dict()
    assert payload["type"] == "Page"
    children = payload["props"]["children"]
    nav = children[0]
    assert nav["type"] == "Stack"
    button_labels = [c["props"]["label"] for c in nav["props"]["children"] if c.get("type") == "Button"]
    for expected in ("Files", "Pull Requests", "Issues", "Actions", "Commits", "Forks"):
        assert expected in button_labels


@pytest.mark.asyncio
async def test_center_panel_repo_header_stats():
    ctx = await _seeded_ctx()
    # Register more specific /contents/ mock BEFORE generic /repos/octocat/hello-world
    ctx.http.mock_get(
        "/repos/octocat/hello-world/contents/",
        [{"name": "README.md", "path": "README.md", "type": "file"}],
    )
    ctx.http.mock_get(
        "/repos/octocat/hello-world",
        {
            "full_name": "octocat/hello-world",
            "name": "hello-world",
            "description": "My awesome test repo",
            "stargazers_count": 42,
            "forks_count": 7,
            "open_issues_count": 3,
            "default_branch": "main",
            "fork": True,
            "parent": {"full_name": "upstream-org/hello-world"},
        },
    )
    result = await panels_browser.center(ctx, repo="octocat/hello-world", tab="files")
    payload = result.to_dict()
    assert payload["type"] == "Page"
    children = payload["props"]["children"]

    # Verify fork alert using _find_nodes
    alerts = _find_nodes(payload, "Alert")
    assert any("Forked from upstream-org/hello-world" in a.get("props", {}).get("message", "") for a in alerts)

    # Verify stats using _find_nodes
    stats_list = _find_nodes(payload, "Stats")
    assert len(stats_list) >= 1
    stat_items = stats_list[0].get("props", {}).get("children", [])
    stat_labels = [s.get("props", {}).get("label") for s in stat_items]
    assert "Stars" in stat_labels
    assert "Forks" in stat_labels
    assert "Open Issues" in stat_labels
    assert "Branch" in stat_labels


@pytest.mark.asyncio
async def test_center_panel_pull_requests_tab():
    ctx = await _seeded_ctx()
    ctx.http.mock_get(
        "/repos/octocat/hello-world/pulls",
        [
            {
                "number": 42,
                "title": "Rich tabs feature",
                "state": "open",
                "user": {"login": "octocat"},
                "head": {"ref": "feature/rich-ui"},
                "base": {"ref": "main"},
                "draft": False,
                "created_at": "2026-11-27T12:00:00Z",
                "body": "Implements rich tabs in center panel.",
                "labels": [{"name": "enhancement"}],
                "assignees": [{"login": "dimasickky"}],
                "html_url": "https://github.com/octocat/hello-world/pull/42",
            }
        ],
    )
    result = await panels_browser.center(ctx, repo="octocat/hello-world", tab="pulls")
    payload = result.to_dict()
    assert payload["type"] == "Page"
    found_list = any(c.get("type") == "List" for c in payload["props"]["children"])
    assert found_list, "Expected List component in PRs view"


@pytest.mark.asyncio
async def test_center_panel_pull_requests_empty():
    ctx = await _seeded_ctx()
    ctx.http.mock_get("/repos/octocat/hello-world/pulls", [])
    result = await panels_browser.center(ctx, repo="octocat/hello-world", tab="pulls")
    payload = result.to_dict()
    assert payload["type"] == "Page"
    found_empty = any(c.get("type") == "Empty" for c in payload["props"]["children"])
    assert found_empty, "Expected Empty component when no PRs exist"


@pytest.mark.asyncio
async def test_center_panel_issues_tab():
    ctx = await _seeded_ctx()
    ctx.http.mock_get(
        "/repos/octocat/hello-world/issues",
        [
            {
                "number": 10,
                "title": "Need dark mode support for diffs",
                "state": "open",
                "user": {"login": "valik"},
                "comments": 3,
                "created_at": "2026-11-26T10:00:00Z",
                "body": "Ensure contrast ratio meets standards.",
                "labels": [{"name": "ui"}],
                "assignees": [],
                "html_url": "https://github.com/octocat/hello-world/issues/10",
            }
        ],
    )
    result = await panels_browser.center(ctx, repo="octocat/hello-world", tab="issues")
    payload = result.to_dict()
    assert payload["type"] == "Page"
    found_list = any(c.get("type") == "List" for c in payload["props"]["children"])
    assert found_list, "Expected List component in Issues view"


@pytest.mark.asyncio
async def test_center_panel_actions_tab():
    ctx = await _seeded_ctx()
    ctx.http.mock_get(
        "/repos/octocat/hello-world/actions/runs",
        {
            "workflow_runs": [
                {
                    "id": 999,
                    "name": "CI Tests",
                    "display_title": "Run unit & integration tests",
                    "status": "completed",
                    "conclusion": "success",
                    "head_branch": "main",
                    "event": "push",
                    "created_at": "2026-11-27T14:00:00Z",
                    "html_url": "https://github.com/octocat/hello-world/actions/runs/999",
                }
            ]
        },
    )
    result = await panels_browser.center(ctx, repo="octocat/hello-world", tab="actions")
    payload = result.to_dict()
    assert payload["type"] == "Page"
    found_list = any(c.get("type") == "List" for c in payload["props"]["children"])
    assert found_list, "Expected List component in Actions tab"


@pytest.mark.asyncio
async def test_center_panel_commits_timeline_tab():
    ctx = await _seeded_ctx()
    ctx.http.mock_get(
        "/repos/octocat/hello-world/commits",
        [
            {
                "sha": "1234567890abcdef1234567890abcdef12345678",
                "commit": {
                    "message": "feat: rich tabs for github connector",
                    "author": {"name": "dimasickky", "date": "2026-11-27T16:00:00Z"},
                },
                "author": {"login": "dimasickky"},
                "html_url": "https://github.com/octocat/hello-world/commit/1234567890abcdef",
            }
        ],
    )
    result = await panels_browser.center(ctx, repo="octocat/hello-world", tab="commits")
    payload = result.to_dict()
    assert payload["type"] == "Page"
    found_timeline = any(c.get("type") == "Timeline" for c in payload["props"]["children"])
    assert found_timeline, "Expected Timeline component in Commits tab"


@pytest.mark.asyncio
async def test_center_panel_forks_tab():
    ctx = await _seeded_ctx()
    ctx.http.mock_get(
        "/repos/octocat/hello-world/forks",
        [
            {
                "id": 555,
                "name": "hello-world",
                "full_name": "dimasickky/hello-world",
                "owner": {"login": "dimasickky"},
                "stargazers_count": 10,
                "html_url": "https://github.com/dimasickky/hello-world",
            }
        ],
    )
    ctx.http.mock_get(
        "/repos/octocat/hello-world",
        {
            "full_name": "octocat/hello-world",
            "fork": True,
            "parent": {"full_name": "upstream/hello-world", "default_branch": "main"},
        },
    )
    result = await panels_browser.center(ctx, repo="octocat/hello-world", tab="forks")
    payload = result.to_dict()
    assert payload["type"] == "Page"
    found_card = len(_find_nodes(payload, "Card")) > 0
    assert found_card, "Expected Card component in Forks tab"
    found_list = len(_find_nodes(payload, "List")) > 0
    assert found_list, "Expected List component in Forks tab"


@pytest.mark.asyncio
async def test_sidebar_fork_stats_and_indicators():
    ctx = await _seeded_ctx()
    ctx.http.mock_get("/user/repos", [
        {
            "id": 1,
            "name": "my-fork",
            "full_name": "octocat/my-fork",
            "private": False,
            "fork": True,
            "parent": {"full_name": "upstream/my-fork"},
            "stargazers_count": 5,
            "language": "Python",
        },
        {
            "id": 2,
            "name": "original-repo",
            "full_name": "octocat/original-repo",
            "private": False,
            "fork": False,
            "stargazers_count": 12,
            "language": "TypeScript",
        },
    ])
    result = await panels.sidebar(ctx)
    payload = result.to_dict()
    assert payload["type"] == "Stack"
    stats = [c for c in payload["props"]["children"] if c.get("type") == "Stats"]
    assert len(stats) == 1
    stat_labels = [s["props"]["label"] for s in stats[0]["props"]["children"]]
    assert "Repositories" in stat_labels
    assert "Forks" in stat_labels
