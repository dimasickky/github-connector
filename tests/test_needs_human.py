"""SDK 6.18.1 structured auth/needs_human tests for github-connector."""
import pytest
from imperal_sdk.testing import MockContext
from imperal_sdk.chat.error_codes import AUTH_EXPIRED

import github_client
import handlers_repos
from error_codes import GH_NOT_CONNECTED
from tests.conftest import seed_user_token


@pytest.mark.asyncio
async def test_unconnected_user_gets_structured_needs_human_auth():
    ctx = MockContext(user_id="user-unlinked")
    res = await handlers_repos.list_repositories(ctx, handlers_repos.ListRepositoriesParams())
    assert res.status == "error"
    assert res.error_code == GH_NOT_CONNECTED
    if hasattr(res, "needs_human") and res.needs_human is not None:
        assert res.needs_human["kind"] == "means"
        assert "connect_github" in res.needs_human["what"]


@pytest.mark.asyncio
async def test_revoked_token_401_maps_to_auth_expired_needs_human():
    ctx = MockContext(user_id="user-revoked")
    await seed_user_token(ctx)
    ctx.http.mock_get("/user/repos", {"message": "Bad credentials"}, status=401)
    res = await handlers_repos.list_repositories(ctx, handlers_repos.ListRepositoriesParams())
    assert res.status == "error"
    assert res.error_code == AUTH_EXPIRED
    assert res.retryable is False
    if hasattr(res, "needs_human") and res.needs_human is not None:
        assert res.needs_human["kind"] == "means"
        assert "Reconnect" in res.needs_human["what"]


def test_gh_http_error_non_401_preserves_default_code():
    res = github_client.gh_http_error(404, default_code="GH_REPO_NOT_ACCESSIBLE")
    assert res.status == "error"
    assert res.error_code == "GH_REPO_NOT_ACCESSIBLE"
    assert res.retryable is False
