"""Git access. Every call is explicit about its worktree; nothing is resolved from cwd."""

from __future__ import annotations

import contextlib
import hashlib
import re
from collections.abc import Generator, Sequence
from pathlib import Path

from . import actor


class GitError(RuntimeError):
    pass


def git(
    worktree: Path,
    *args: str,
    check: bool = True,
    env: dict[str, str] | None = None,
    input: str | None = None,
) -> str:
    argv = ["git", "-C", str(worktree), *args]
    if env:
        # On the command line, not in the process environment: a SudoActor with no
        # agent environment runs `sudo -H`, which resets the environment, and a lost
        # GIT_INDEX_FILE would point `git add` at the agent's real index.
        argv = ["env", *(f"{k}={v}" for k, v in env.items()), *argv]
    proc = actor.current().run_argv(argv, input=input)
    if check and proc.returncode != 0:
        raise GitError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc.stdout


def worktree_root(start: Path) -> Path:
    out = git(start, "rev-parse", "--show-toplevel").strip()
    if not out:
        raise GitError(f"not a git worktree: {start}")
    return Path(out).resolve()


def locate(start: Path) -> tuple[Path, Path]:
    """`worktree_root` and `repo_identity` from one git process: every command that
    opens the ledger needs both, and a spawn is most of what either costs."""
    lines = git(
        start, "rev-parse", "--show-toplevel", "--path-format=absolute", "--git-common-dir"
    ).splitlines()
    if len(lines) != 2 or not lines[0].strip():
        raise GitError(f"not a git worktree: {start}")
    return Path(lines[0].strip()).resolve(), Path(lines[1].strip()).resolve().parent


def repo_identity(worktree: Path) -> Path:
    """The canonical repository path — the *common* git dir, shared by all worktrees.

    R13.3: the ledger is keyed by this, not by the worktree, so pruning a worktree
    never orphans its runs.
    """
    common = git(worktree, "rev-parse", "--path-format=absolute", "--git-common-dir").strip()
    return Path(common).resolve().parent


def head(worktree: Path) -> str:
    return git(worktree, "rev-parse", "HEAD").strip()


_SHA = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")


def blob_sha_at_head(worktree: Path, rel_path: str) -> tuple[str, str]:
    """(blob_sha, commit_sha) for a path as committed — never the working-tree copy."""
    # One process for both. Unchecked, since a missing path fails the whole call:
    # each line is judged on its own, as two separate calls would judge them.
    lines = git(worktree, "rev-parse", "HEAD", f"HEAD:{rel_path}", check=False).splitlines()
    commit = lines[0].strip() if lines else ""
    if not _SHA.fullmatch(commit):
        raise GitError(f"git rev-parse HEAD failed in {worktree}")
    out = lines[1].strip() if len(lines) > 1 else ""
    if not out or " " in out:
        raise GitError(f"{rel_path} is not committed at HEAD")
    return out, commit


def show_at_head(worktree: Path, rel_path: str) -> str:
    return git(worktree, "show", f"HEAD:{rel_path}")


def tracked_at_head(worktree: Path, paths: list[str]) -> set[str]:
    """Which of `paths` exist in the HEAD commit — so a path absent here is a new file."""
    if not paths:
        return set()
    out = git(worktree, "ls-tree", "-r", "--name-only", "-z", "HEAD", "--", *paths)
    return {p for p in out.split("\0") if p}


def status_porcelain(worktree: Path) -> list[tuple[str, str]]:
    out = git(worktree, "status", "--porcelain=v1", "-uall", "--no-renames")
    entries = []
    for line in out.splitlines():
        if not line.strip():
            continue
        entries.append((line[:2], line[3:].strip()))
    return entries


def ignored_paths(worktree: Path, paths: Sequence[str]) -> set[str]:
    """Which of `paths` git's ignore rules match, tracked or not (#98).

    `--no-index` because check-ignore otherwise never reports a tracked path. No `-v`:
    it would print negated (`!`) matches too. Exit 1 means nothing matched.
    """
    if not paths:
        return set()
    out = git(
        worktree,
        "check-ignore",
        "--no-index",
        "--stdin",
        "-z",
        check=False,
        input="".join(f"{p}\0" for p in paths),
    )
    return {p for p in out.split("\0") if p}


def paths_committed_since(worktree: Path, sha: str) -> set[str]:
    """Every path any commit in `sha..HEAD` names, hand commits and removals included (#232).

    `--no-renames` because rename detection names only the new path of a rename.
    """
    out = git(worktree, "log", "--no-renames", "--format=", "--name-only", "-z", f"{sha}..HEAD")
    return {p.strip() for p in out.split("\0") if p.strip()}


def is_dirty(worktree: Path) -> bool:
    return bool(status_porcelain(worktree))


def dirty_paths(worktree: Path) -> set[str]:
    return {path for _, path in status_porcelain(worktree)}


def changed_paths(worktree: Path) -> set[str]:
    """Tracked modifications plus untracked files, relative to the worktree root."""
    return dirty_paths(worktree)


def committed_since(worktree: Path, base: str) -> set[str]:
    """Paths that differ between `base` and HEAD, relative to the worktree root."""
    out = git(worktree, "diff", "--name-only", base, "HEAD")
    return {line for line in out.splitlines() if line}


def diff_text(worktree: Path) -> str:
    return git(worktree, "diff")


_index_paths: dict[Path, Path] = {}


def _index_path(worktree: Path) -> Path:
    """Where a worktree's index lives. It never moves, and `tree_hash` runs several
    times per command, so it is asked of git once per worktree per process."""
    if worktree not in _index_paths:
        _index_paths[worktree] = Path(
            git(worktree, "rev-parse", "--path-format=absolute", "--git-path", "index").strip()
        )
    return _index_paths[worktree]


def tree_hash(worktree: Path, roots: list[str]) -> str:
    """Hash of working-tree content under the given roots: tracked and untracked,
    ignored files excluded. Independent of index and commit state, so the same
    content hashes the same before and after it is staged or committed.

    Backs `no_change_since_last_run` (§6) and the refactor-phase skip (§6.1).

    The content is read by `git add -A` into a throwaway index, seeded from the
    real one (mtime included) so git's stat cache spares unchanged files a
    re-hash. The real index is never touched: staging derives commits from it.
    `GIT_INDEX_FILE` must be absolute, since `git -C` moves the cwd. `add` takes
    no pathspec, because a root that exists neither on disk nor in the index is
    a pathspec error, and an artifact path is hashed before `regenerate` may have
    created it. The temp dir, the copy and the git calls all go through the
    actor: in split mode they are the agent's, not the runner's.
    """
    real_index = _index_path(worktree)
    act = actor.current()
    h = hashlib.sha256()
    tmp = act.make_temp_dir("tdd-tree-hash-")
    try:
        index = tmp / "index"
        # `cp -p`: the copy must keep the real index's mtime. Git re-reads any entry
        # not older than its index file ("racy git"); a fresh mtime would let a
        # same-size edit made in the same second pass as clean. The copy only seeds
        # the stat cache, so a failed one (no index yet) just starts from empty.
        act.run_argv(["cp", "-p", str(real_index), str(index)])
        env = {"GIT_INDEX_FILE": str(index)}
        git(worktree, "add", "-A", env=env)
        for root in sorted(roots):
            h.update(root.encode())
            h.update(git(worktree, "ls-files", "-s", "--", root, env=env).encode())
    finally:
        act.remove_tree(tmp)
    return h.hexdigest()


def add(worktree: Path, paths: list[str]) -> None:
    if paths:
        git(worktree, "add", "--", *paths)


def reset_index(worktree: Path) -> None:
    git(worktree, "reset", "-q")


def commit(worktree: Path, message: str, trailers: dict[str, str]) -> str:
    body = message
    if trailers:
        body += "\n\n" + "\n".join(f"{k}: {v}" for k, v in trailers.items())
    git(worktree, "commit", "-q", "-m", body)
    return head(worktree)


def checkout_paths(worktree: Path, paths: list[str]) -> None:
    if paths:
        git(worktree, "checkout", "--", *paths)


def staged_paths(worktree: Path) -> list[str]:
    out = git(worktree, "diff", "--cached", "--name-only", "--no-renames")
    return [p for p in out.splitlines() if p.strip()]


@contextlib.contextmanager
def temporary_worktree(
    worktree: Path, sha: str, link_ignored_under: Sequence[str] = ()
) -> Generator[Path, None, None]:
    tmp_dir = actor.current().make_temp_dir("tdd-probe-")
    try:
        git(worktree, "worktree", "add", "--detach", str(tmp_dir), sha)
        for root in link_ignored_under:
            root_path = worktree / root
            listing = git(
                worktree, "ls-files", "-o", "-i", "--exclude-standard", "--directory", "--", root
            )
            for entry in listing.splitlines():
                entry = entry.rstrip("/")
                rel = entry[len(root) + 1 :] if entry.startswith(root + "/") else entry
                if not rel or "/" in rel:
                    continue
                src = root_path / rel
                dst = tmp_dir / root / rel
                if dst.exists() or dst.is_symlink():
                    continue
                try:
                    actor.current().link(src, dst)
                except OSError:
                    pass
        yield tmp_dir
    finally:
        try:
            git(worktree, "worktree", "remove", "--force", str(tmp_dir))
        except GitError:
            pass
        actor.current().remove_tree(tmp_dir)
