"""github-connector · content tools — branches and file commits.

create_branch and create_or_update_file (P4, write, non-destructive) only
ever add a new ref or a new commit — they never touch anything that already
exists. delete_branch (P5, destructive) is the one tool here that removes
something, so it carries its own two-step confirm flow, same pattern as
merge_pull_request / close_pull_request_or_issue.
"""
import base64

from imperal_sdk import ActionResult, sdl
from app import chat
from models import (
    CreateBranchParams, CreateOrUpdateFileParams, DeleteBranchParams, DeleteBranchesParams,
    DeleteFileParams, DeleteFilesParams, Branch, CommitResult, DestructiveActionResult,
)
from handlers_repos import _get_token, _split_repo
import bulk
import github_client


@chat.function(
    "create_branch",
    description="Create a new branch in a connected GitHub repository, from an existing branch/tag/commit (defaults to the repo's default branch).",
    action_type="write",
    data_model=Branch,
    effects=["github.create_branch"],
    event="github-connector-extension.create_branch",
)
async def create_branch(ctx, params: CreateBranchParams) -> ActionResult:
    """Create a new git ref (branch) pointing at from_ref's current commit."""
    token, err = await _get_token(ctx)
    if err:
        return err

    owner, name = _split_repo(params.repo)
    from_ref = params.from_ref
    if not from_ref:
        repo_resp = await github_client.gh_get(ctx, token, f"/repos/{owner}/{name}")
        if repo_resp.status_code >= 400:
            return ActionResult.error(github_client.gh_error_message(repo_resp.status_code), retryable=True)
        from_ref = repo_resp.json().get("default_branch", "main")

    ref_resp = await github_client.gh_get(ctx, token, f"/repos/{owner}/{name}/git/ref/heads/{from_ref}")
    if ref_resp.status_code >= 400:
        return ActionResult.error(github_client.gh_error_message(ref_resp.status_code), retryable=True)
    base_sha = ref_resp.json()["object"]["sha"]

    resp = await github_client.gh_post(
        ctx, token, f"/repos/{owner}/{name}/git/refs",
        json_body={"ref": f"refs/heads/{params.name}", "sha": base_sha},
    )
    if resp.status_code >= 400:
        return ActionResult.error(github_client.gh_error_message(resp.status_code), retryable=True)

    data = resp.json()
    branch = Branch(id=params.name, title=params.name, kind="branch",
                     ref=data.get("ref", ""), sha=data.get("object", {}).get("sha", ""))
    return ActionResult.success(branch, summary=f"Created branch '{params.name}' in {params.repo}")


@chat.function(
    "create_or_update_file",
    description="Create or update a single file in a connected GitHub repository — this IS a commit (one file per call).",
    action_type="write",
    data_model=CommitResult,
    effects=["github.commit_file"],
    event="github-connector-extension.create_or_update_file",
)
async def create_or_update_file(ctx, params: CreateOrUpdateFileParams) -> ActionResult:
    """Create or update one file on a branch, i.e. make a single-file commit."""
    token, err = await _get_token(ctx)
    if err:
        return err

    owner, name = _split_repo(params.repo)

    existing = await github_client.gh_get(
        ctx, token, f"/repos/{owner}/{name}/contents/{params.path}",
        params={"ref": params.branch},
    )
    body = {
        "message": params.message,
        "content": base64.b64encode(params.content.encode()).decode(),
        "branch": params.branch,
    }
    if existing.status_code == 200:
        body["sha"] = existing.json()["sha"]

    resp = await github_client.gh_put(
        ctx, token, f"/repos/{owner}/{name}/contents/{params.path}", json_body=body,
    )
    if resp.status_code >= 400:
        return ActionResult.error(github_client.gh_error_message(resp.status_code), retryable=True)

    data = resp.json()
    commit_sha = data.get("commit", {}).get("sha", "")
    result = CommitResult(id=commit_sha, title=params.message, kind="commit",
                          sha=commit_sha, branch=params.branch)
    return ActionResult.success(result, summary=f"Committed '{params.message}' to {params.branch} in {params.repo}")


@chat.function(
    "delete_branch",
    description=(
        "Delete a branch in a connected GitHub repository. Irreversible if the branch has no other pointer to it, "
        "so it requires an explicit confirm=true on a second call — the first call only previews the deletion."
    ),
    action_type="destructive",
    data_model=DestructiveActionResult,
    effects=["github.delete_branch"],
    event="github-connector-extension.delete_branch",
)
async def delete_branch(ctx, params: DeleteBranchParams) -> ActionResult:
    """Delete a branch ref. Own explicit two-step confirm-flow (same pattern
    as merge_pull_request / close_pull_request_or_issue)."""
    token, err = await _get_token(ctx)
    if err:
        return err

    owner, name = _split_repo(params.repo)

    if not params.confirm:
        await ctx.log(
            f"delete_branch: preview only (awaiting confirm) — '{params.branch}' in {params.repo}",
            level="info",
        )
        return ActionResult.success(
            DestructiveActionResult(
                id=params.branch, title=params.branch, kind="branch",
                action="delete", needs_confirmation=True,
            ),
            summary=(
                f"This will delete branch '{params.branch}' in {params.repo} — irreversible. "
                "Call again with confirm=true to actually delete it."
            ),
        )

    resp = await github_client.gh_delete(ctx, token, f"/repos/{owner}/{name}/git/refs/heads/{params.branch}")
    if resp.status_code >= 400:
        await ctx.log(f"delete_branch: GitHub rejected delete of '{params.branch}' in {params.repo}", level="error")
        return ActionResult.error(github_client.gh_error_message(resp.status_code), retryable=True)

    await ctx.log(f"delete_branch: deleted '{params.branch}' in {params.repo}", level="info")
    return ActionResult.success(
        DestructiveActionResult(
            id=params.branch, title=params.branch, kind="branch",
            action="delete", needs_confirmation=False,
        ),
        summary=f"Deleted branch '{params.branch}' in {params.repo}.",
    )


@chat.function(
    "delete_branches",
    description=(
        "Delete SEVERAL branches at once in a connected GitHub repository — the batch "
        "version of delete_branch, for cleaning up merged feature branches. Requires an "
        "explicit confirm=true on a second call; the first call only previews which "
        "branches would be deleted."
    ),
    action_type="destructive",
    data_model=bulk.BulkResult,
    effects=["github.delete_branch"],
    event="github-connector-extension.delete_branches",
)
async def delete_branches(ctx, params: DeleteBranchesParams) -> ActionResult:
    """Delete a set of branch refs, bounded and reported per branch.

    The realistic use is post-merge cleanup, where doing it one call at a time
    is exactly the complaint that started this work. Everything about the
    shape — preview, ceiling, bounded fan-out, per-item report — comes from
    bulk.py so this cannot drift from the other batch tools.

    A branch that is already gone, protected, or simply misspelled fails on
    its own without touching the rest: on a cleanup run, "six of eight went,
    these two didn't and here's why" is a far more useful answer than an
    all-or-nothing refusal.
    """
    bad = bulk.validate_batch(params.branches, "branches")
    if bad:
        return bad

    token, err = await _get_token(ctx)
    if err:
        return err

    owner, name = _split_repo(params.repo)

    if not params.confirm:
        await ctx.log(
            f"delete_branches: preview only (awaiting confirm) — "
            f"{len(params.branches)} branch(es) in {params.repo}",
            level="info",
        )
        return bulk.preview(
            "delete", params.branches, "branch",
            detail=f"Deleting a branch in {params.repo} is irreversible "
                   f"if nothing else points at its commits.",
        )

    async def _delete_one(branch: str) -> str | None:
        resp = await github_client.gh_delete(
            ctx, token, f"/repos/{owner}/{name}/git/refs/heads/{branch}")
        if resp.status_code >= 400:
            return github_client.gh_error_message(resp.status_code)
        return None

    result = await bulk.run_bulk("delete", params.branches, "branch", _delete_one)
    await ctx.log(
        f"delete_branches: {result.data.succeeded} deleted, "
        f"{result.data.failed} failed in {params.repo}",
        level="info" if result.data.failed == 0 else "error",
    )
    return result



@chat.function(
    "delete_file",
    description=(
        "Delete a single file in a connected GitHub repository. "
        "Requires an explicit confirm=true on a second call — the first call only previews the deletion."
    ),
    action_type="destructive",
    data_model=DestructiveActionResult,
    effects=["github.delete_file"],
    event="github-connector-extension.delete_file",
)
async def delete_file(ctx, params: DeleteFileParams) -> ActionResult:
    """Delete a single file in a repository with commit message and SHA resolution."""
    token, err = await _get_token(ctx)
    if err:
        return err

    owner, name = _split_repo(params.repo)
    if not owner or not name:
        return ActionResult.error("repo must be 'owner/repo'.", retryable=False)

    if not params.confirm:
        await ctx.log(
            f"delete_file: preview only (awaiting confirm) — '{params.path}' in {params.repo}",
            level="info",
        )
        return ActionResult.success(
            DestructiveActionResult(
                id=params.path, title=params.path, kind="file",
                action="delete", needs_confirmation=True,
            ),
            summary=(
                f"This will delete file '{params.path}' in {params.repo} (commit message: '{params.message}'). "
                "Call again with confirm=true to actually delete it."
            ),
        )

    sha = params.sha
    if not sha:
        q = {"ref": params.branch} if params.branch else {}
        resp_get = await github_client.gh_get(ctx, token, f"/repos/{owner}/{name}/contents/{params.path}", params=q)
        if resp_get.status_code == 404:
            return ActionResult.error(f"File '{params.path}' not found in {params.repo}.", retryable=False)
        if resp_get.status_code >= 400:
            return ActionResult.error(github_client.gh_error_message(resp_get.status_code), retryable=True)
        data = resp_get.json()
        sha = data.get("sha", "") if isinstance(data, dict) else ""
        if not sha:
            return ActionResult.error(f"Could not determine SHA for '{params.path}'.", retryable=False)

    json_body = {
        "message": params.message or f"Delete {params.path}",
        "sha": sha,
    }
    if params.branch:
        json_body["branch"] = params.branch

    resp_del = await github_client.gh_delete(ctx, token, f"/repos/{owner}/{name}/contents/{params.path}", json_body=json_body)
    if resp_del.status_code >= 400:
        await ctx.log(f"delete_file: GitHub rejected delete of '{params.path}' in {params.repo}", level="error")
        return ActionResult.error(github_client.gh_error_message(resp_del.status_code), retryable=True)

    await ctx.log(f"delete_file: deleted '{params.path}' in {params.repo}", level="info")
    return ActionResult.success(
        DestructiveActionResult(
            id=params.path, title=params.path, kind="file",
            action="delete", needs_confirmation=False,
        ),
        summary=f"Deleted file '{params.path}' in {params.repo}.",
    )


@chat.function(
    "delete_files",
    description=(
        "Delete SEVERAL files at once in a connected GitHub repository — the batch version "
        "of delete_file. Requires an explicit confirm=true on a second call; the first call "
        "only previews which files would be deleted."
    ),
    action_type="destructive",
    data_model=bulk.BulkResult,
    effects=["github.delete_file"],
    event="github-connector-extension.delete_files",
)
async def delete_files(ctx, params: DeleteFilesParams) -> ActionResult:
    """Delete a set of files across a repository, bounded and reported per file."""
    bad = bulk.validate_batch(params.paths, "files")
    if bad:
        return bad

    token, err = await _get_token(ctx)
    if err:
        return err

    owner, name = _split_repo(params.repo)
    if not owner or not name:
        return ActionResult.error("repo must be 'owner/repo'.", retryable=False)

    if not params.confirm:
        await ctx.log(
            f"delete_files: preview only (awaiting confirm) — "
            f"{len(params.paths)} file(s) in {params.repo}",
            level="info",
        )
        return bulk.preview(
            "delete", params.paths, "file",
            detail=f"Deleting files in {params.repo} commits deletions to the repository.",
        )

    async def _delete_one(path: str) -> str | None:
        q = {"ref": params.branch} if params.branch else {}
        resp_get = await github_client.gh_get(ctx, token, f"/repos/{owner}/{name}/contents/{path}", params=q)
        if resp_get.status_code == 404:
            return f"file '{path}' not found"
        if resp_get.status_code >= 400:
            return github_client.gh_error_message(resp_get.status_code)
        data = resp_get.json()
        sha = data.get("sha", "") if isinstance(data, dict) else ""
        if not sha:
            return f"could not determine sha for '{path}'"

        json_body = {
            "message": f"{params.message}: {path}" if params.message else f"Delete {path}",
            "sha": sha,
        }
        if params.branch:
            json_body["branch"] = params.branch

        resp_del = await github_client.gh_delete(ctx, token, f"/repos/{owner}/{name}/contents/{path}", json_body=json_body)
        if resp_del.status_code >= 400:
            return github_client.gh_error_message(resp_del.status_code)
        return None

    result = await bulk.run_bulk("delete", params.paths, "file", _delete_one)
    await ctx.log(
        f"delete_files: {result.data.succeeded} deleted, "
        f"{result.data.failed} failed in {params.repo}",
        level="info" if result.data.failed == 0 else "error",
    )
    return result
