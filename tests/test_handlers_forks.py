"""Tests for fork management tools in handlers_repos.py.

Covers:
- fork_repository: not connected, invalid repo, fork creation success, fork into org
- sync_fork: not connected, invalid repo, not a fork, conflict (409), success
- list_forks: not connected, invalid repo, pagination and sorting
"""
import pytest
from imperal_sdk.testing import MockContext
import handlers_repos
from tests.conftest import seed_user_token
from models import ForkRepositoryParams, SyncForkParams, ListForksParams


async def _seeded_ctx(user_id="user-1"):
    ctx = MockContext(user_id=user_id)
    await seed_user_token(ctx)
    return ctx


@pytest.mark.asyncio
async def test_fork_repository_not_connected():
    ctx = MockContext(user_id="user-2")
    result = await handlers_repos.fork_repository(
        ctx, ForkRepositoryParams(repo="upstream-owner/repo")
    )
    assert result.status == "error"


@pytest.mark.asyncio
async def test_fork_repository_invalid_repo():
    ctx = await _seeded_ctx()
    result = await handlers_repos.fork_repository(
        ctx, ForkRepositoryParams(repo="invalid-repo-name")
    )
    assert result.status == "error"
    assert result.error_code == "GH_REPO_NOT_ACCESSIBLE"


@pytest.mark.asyncio
async def test_fork_repository_success():
    ctx = await _seeded_ctx()
    ctx.http.mock_post(
        "/repos/upstream-owner/cool-repo/forks",
        {
            "id": 9999,
            "name": "cool-repo",
            "full_name": "octocat/cool-repo",
            "private": False,
            "default_branch": "main",
            "stargazers_count": 5,
            "language": "Python",
            "fork": True,
            "parent": {"full_name": "upstream-owner/cool-repo"},
            "html_url": "https://github.com/octocat/cool-repo",
        },
    )
    result = await handlers_repos.fork_repository(
        ctx,
        ForkRepositoryParams(
            repo="upstream-owner/cool-repo",
            name="cool-repo",
            default_branch_only=True,
        ),
    )
    assert result.status == "success"
    assert result.data.full_name == "octocat/cool-repo"
    assert result.data.fork is True
    assert result.data.parent == "upstream-owner/cool-repo"
    assert "Forked 'upstream-owner/cool-repo'" in result.summary


@pytest.mark.asyncio
async def test_fork_repository_to_org():
    ctx = await _seeded_ctx()
    ctx.http.mock_post(
        "/repos/upstream-owner/cool-repo/forks",
        {
            "id": 10001,
            "name": "cool-repo-fork",
            "full_name": "my-org/cool-repo-fork",
            "private": True,
            "default_branch": "main",
            "fork": True,
            "parent": {"full_name": "upstream-owner/cool-repo"},
            "html_url": "https://github.com/my-org/cool-repo-fork",
        },
    )
    result = await handlers_repos.fork_repository(
        ctx,
        ForkRepositoryParams(
            repo="upstream-owner/cool-repo",
            organization="my-org",
            name="cool-repo-fork",
        ),
    )
    assert result.status == "success"
    assert result.data.full_name == "my-org/cool-repo-fork"
    assert result.data.parent == "upstream-owner/cool-repo"


@pytest.mark.asyncio
async def test_sync_fork_not_connected():
    ctx = MockContext(user_id="user-2")
    result = await handlers_repos.sync_fork(ctx, SyncForkParams(repo="octocat/cool-repo"))
    assert result.status == "error"


@pytest.mark.asyncio
async def test_sync_fork_invalid_repo():
    ctx = await _seeded_ctx()
    result = await handlers_repos.sync_fork(ctx, SyncForkParams(repo="invalid-repo"))
    assert result.status == "error"
    assert result.error_code == "GH_REPO_NOT_ACCESSIBLE"


@pytest.mark.asyncio
async def test_sync_fork_not_a_fork_auto_detected():
    ctx = await _seeded_ctx()
    ctx.http.mock_get(
        "/repos/octocat/my-standalone-repo",
        {
            "id": 1234,
            "name": "my-standalone-repo",
            "full_name": "octocat/my-standalone-repo",
            "fork": False,
            "default_branch": "main",
        },
    )
    result = await handlers_repos.sync_fork(
        ctx, SyncForkParams(repo="octocat/my-standalone-repo")
    )
    assert result.status == "error"
    assert result.error_code == "GH_FORK_NOT_A_FORK"


@pytest.mark.asyncio
async def test_sync_fork_conflict():
    ctx = await _seeded_ctx()
    ctx.http.mock_get(
        "/repos/octocat/my-forked-repo",
        {
            "id": 1235,
            "name": "my-forked-repo",
            "full_name": "octocat/my-forked-repo",
            "fork": True,
            "default_branch": "main",
            "parent": {"full_name": "upstream/my-forked-repo"},
        },
    )
    ctx.http.mock_post(
        "/repos/octocat/my-forked-repo/merge-upstream",
        {"message": "Merge conflict between upstream and fork"},
        status=409,
    )
    result = await handlers_repos.sync_fork(
        ctx, SyncForkParams(repo="octocat/my-forked-repo")
    )
    assert result.status == "error"
    assert result.error_code == "GH_FORK_SYNC_CONFLICT"
    assert "conflict" in result.error.lower()


@pytest.mark.asyncio
async def test_sync_fork_success():
    ctx = await _seeded_ctx()
    ctx.http.mock_get(
        "/repos/octocat/my-forked-repo",
        {
            "id": 1235,
            "name": "my-forked-repo",
            "full_name": "octocat/my-forked-repo",
            "fork": True,
            "default_branch": "main",
            "parent": {"full_name": "upstream/my-forked-repo"},
        },
    )
    ctx.http.mock_post(
        "/repos/octocat/my-forked-repo/merge-upstream",
        {
            "message": "Successfully fetched and merged commits from upstream/my-forked-repo:main.",
            "merge_type": "fast-forward",
            "base_branch": "octocat:main",
        },
    )
    result = await handlers_repos.sync_fork(
        ctx, SyncForkParams(repo="octocat/my-forked-repo", branch="main")
    )
    assert result.status == "success"
    assert result.data.merge_type == "fast-forward"
    assert "Successfully synced fork 'octocat/my-forked-repo'" in result.summary


@pytest.mark.asyncio
async def test_list_forks_not_connected():
    ctx = MockContext(user_id="user-2")
    result = await handlers_repos.list_forks(ctx, ListForksParams(repo="octocat/cool-repo"))
    assert result.status == "error"


@pytest.mark.asyncio
async def test_list_forks_invalid_repo():
    ctx = await _seeded_ctx()
    result = await handlers_repos.list_forks(ctx, ListForksParams(repo="invalid-repo"))
    assert result.status == "error"
    assert result.error_code == "GH_REPO_NOT_ACCESSIBLE"


@pytest.mark.asyncio
async def test_list_forks_success():
    ctx = await _seeded_ctx()
    ctx.http.mock_get(
        "/repos/upstream/cool-repo/forks",
        [
            {
                "id": 555,
                "name": "cool-repo",
                "full_name": "forker1/cool-repo",
                "private": False,
                "default_branch": "main",
                "stargazers_count": 2,
                "language": "Python",
                "fork": True,
                "parent": {"full_name": "upstream/cool-repo"},
                "html_url": "https://github.com/forker1/cool-repo",
            },
            {
                "id": 556,
                "name": "cool-repo",
                "full_name": "forker2/cool-repo",
                "private": False,
                "default_branch": "main",
                "stargazers_count": 0,
                "language": "Python",
                "fork": True,
                "parent": {"full_name": "upstream/cool-repo"},
                "html_url": "https://github.com/forker2/cool-repo",
            },
        ],
    )
    result = await handlers_repos.list_forks(
        ctx, ListForksParams(repo="upstream/cool-repo", sort="newest", page=1, per_page=10)
    )
    assert result.status == "success"
    assert len(result.data.items) == 2
    assert result.data.items[0].full_name == "forker1/cool-repo"
    assert result.data.items[0].fork is True
    assert result.data.items[0].parent == "upstream/cool-repo"
    assert "2 fork(s)" in result.summary
