#!/usr/bin/env python3
"""Versioning audit for the git repos you own (read-only, no fetch unless --fetch).

  audit.py                      every owned repo under the configured roots
  audit.py PATH [PATH...]       those repos only
  audit.py --one PATH           one-line status for hooks (silent if not a repo)
  audit.py --fetch ...          git fetch --tags first (github.com, or "fetchHosts" in the config)
  audit.py --json ...           machine-readable
  audit.py --all                include repos the config doesn't list as owned

Config: $REPO_RELEASE_CONFIG, else ~/.config/repo-release/config.json. See
templates/config.example.json. Only the no-path form needs it.

Per repo: remote, default branch, newest X.Y.Z tag, commits on the remote
default branch since it, version file and value, CHANGELOG Unreleased state,
release automation, and a verdict:

  OK          tag is current, or only docs/CI/tests changed since it
  RELEASE-DUE releasable commits since the newest tag
  NO-TAGS     has a version but has never been tagged
  MISMATCH    version file disagrees with the newest tag (and isn't the next one)
  NO-VERSION  nothing declares a version
  EXEMPT      owned, but no release process by design ("exempt" in the config)
  ARCHIVED    *-ARCHIVED-* path, skipped
"""
from __future__ import annotations

import fnmatch
import functools
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HOME = Path.home()


def config_path() -> Path:
    return Path(os.environ.get("REPO_RELEASE_CONFIG") or HOME / ".config/repo-release/config.json").expanduser()


@functools.lru_cache(maxsize=1)
def config() -> dict:
    try:
        return json.loads(config_path().read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def owned(slug: str) -> bool:
    """Does the config say this repo's releases are yours? "acme" covers every acme/ repo."""
    return any(fnmatch.fnmatch(slug.lower(), p.lower() if "/" in p else f"{p.lower()}/*")
               for p in config().get("owned", []))


SEMVER_TAG = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")
# Paths whose changes alone don't need a release. Markdown is documentation,
# except where it's the product: skills, agents, commands and rules.
NON_RELEASE = re.compile(
    r"^(\.github/|docs/|tests?/|\.gitignore$|\.gitleaksignore$|\.vscode/|\.claude/"
    r"|(?!(?:.*/)?(?:skills|agents|commands|rules)/).*\.md$)")
AUTOMATION = {
    ".github/workflows/release-pr.yml": "release-pr",
    ".github/workflows/release-please.yml": "release-please",
    "release-please-config.json": "release-please",
    ".changeset/config.json": "changesets",
    ".github/workflows/release.yml": "release-on-tag",
}


def git(repo: Path, *args: str, check: bool = False) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=120)
    if check and r.returncode:
        raise RuntimeError(r.stderr.strip())
    return r.stdout.strip() if r.returncode == 0 else ""


def discover() -> list[Path]:
    found = []
    for root in (Path(r).expanduser() for r in config().get("roots", [])):
        if not root.is_dir():
            continue
        for depth1 in sorted(root.iterdir()):
            for cand in [depth1] + (sorted(depth1.iterdir()) if depth1.is_dir() and not (depth1 / ".git").exists() else []):
                if cand.is_dir() and (cand / ".git").is_dir():
                    found.append(cand)
    return found


def remote_info(repo: Path) -> tuple[str, str, str]:
    remotes = git(repo, "remote").split()
    # In a fork, `upstream` is where releases happen.
    name = next((r for r in ("upstream", "origin") if r in remotes), remotes[0] if remotes else "")
    url = git(repo, "remote", "get-url", name) if name else ""
    slug = re.sub(r"^.*[:/]([^/:]+/[^/]+?)(\.git)?$", r"\1", url) if url else ""
    host = "github.com" if "github.com" in url else (re.sub(r"^(https?://|git@)([^/:]+).*$", r"\2", url) if url else "")
    return name, slug, host


def default_branch(repo: Path, remote: str) -> str:
    head = git(repo, "symbolic-ref", "--short", f"refs/remotes/{remote}/HEAD") if remote else ""
    if head:
        return head.split("/", 1)[1]
    for b in ("main", "master"):
        if git(repo, "rev-parse", "--verify", "-q", f"refs/remotes/{remote}/{b}" if remote else b):
            return b
    return git(repo, "branch", "--show-current") or "main"


def show(repo: Path, ref: str, path: str) -> str | None:
    """File content at ref (the remote default branch), not the working tree."""
    r = subprocess.run(["git", "-C", str(repo), "show", f"{ref}:{path}"], capture_output=True, text=True, timeout=60)
    return r.stdout if r.returncode == 0 else None


def has(repo: Path, ref: str, path: str) -> bool:
    return subprocess.run(["git", "-C", str(repo), "cat-file", "-e", f"{ref}:{path}"], capture_output=True).returncode == 0


def version_file(repo: Path, ref: str) -> tuple[str, str]:
    try:
        first = json.loads(show(repo, ref, ".github/release.json") or "{}").get("versionFiles", [None])[0]
    except (json.JSONDecodeError, IndexError):
        first = None
    if first and first.endswith(".json"):
        v = json.loads(show(repo, ref, first) or "{}").get("version", "")
        if v:
            return first, v
    checks = [
        ("package.json", lambda t: json.loads(t).get("version", "")),
        ("galaxy.yml", lambda t: (re.search(r"^version:\s*['\"]?([^'\"\s]+)", t, re.M) or [None, ""])[1]),
        ("pyproject.toml", lambda t: (re.search(r"^\[(?:project|tool\.poetry)\][^\[]*?^version\s*=\s*['\"]([^'\"]+)", t, re.M | re.S) or [None, ""])[1]),
        ("setup.cfg", lambda t: (re.search(r"^version\s*=\s*(\S+)", t, re.M) or [None, ""])[1]),
        ("Cargo.toml", lambda t: (re.search(r"^version\s*=\s*\"([^\"]+)\"", t, re.M) or [None, ""])[1]),
        ("VERSION", lambda t: t.strip()),
    ]
    for name, read in checks:
        text = show(repo, ref, name)
        if text is not None:
            try:
                v = read(text)
            except (ValueError, json.JSONDecodeError):
                v = ""
            if v:
                return name, v
    return "", ""


def unreleased(repo: Path, ref: str) -> str:
    for name in ("CHANGELOG.md", "CHANGELOG.rst", "changelogs/changelog.yaml"):
        t = show(repo, ref, name)
        if t is None:
            continue
        if name == "CHANGELOG.md":
            m = re.search(r"^## \[?Unreleased\]?\s*$(.*?)(?=^## |\Z)", t, re.M | re.S | re.I)
            if not m:
                return "no Unreleased"
            return "Unreleased has entries" if re.search(r"^\s*[-*] ", m.group(1), re.M) else "Unreleased empty"
        return f"{name} (fragments)" if has(repo, ref, "changelogs/fragments") else name
    return "no CHANGELOG"


def audit(repo: Path, fetch: bool = False) -> dict:
    info: dict = {"path": str(repo).replace(str(HOME), "~"), "name": repo.name}
    if "-ARCHIVED-" in repo.name:
        return {**info, "verdict": "ARCHIVED"}
    remote, slug, host = remote_info(repo)
    info.update(remote=slug or "(no remote)", host=host)
    exempt = config().get("exempt", {})
    if slug in exempt:
        return {**info, "verdict": "EXEMPT", "reason": exempt[slug]}
    if fetch and remote and host in config().get("fetchHosts", ["github.com"]):
        git(repo, "fetch", "-q", "--tags", remote)
    branch = default_branch(repo, remote)
    ref = f"{remote}/{branch}" if remote and git(repo, "rev-parse", "--verify", "-q", f"{remote}/{branch}") else branch
    info["branch"] = ref
    fh = repo / ".git" / "FETCH_HEAD"
    info["fetched_days_ago"] = round((time.time() - fh.stat().st_mtime) / 86400, 1) if fh.exists() else None

    tags = [t for t in git(repo, "tag", "--merged", ref, "--sort=-v:refname").splitlines() if SEMVER_TAG.match(t)]
    tag = tags[0] if tags else ""
    info["tag"] = tag
    if tag:
        info["tag_date"] = git(repo, "log", "-1", "--format=%cs", tag)
        commits = git(repo, "rev-list", "--count", "--no-merges", f"{tag}..{ref}")
        info["commits_since_tag"] = int(commits or 0)
        files = git(repo, "diff", "--name-only", f"{tag}..{ref}").splitlines()
        info["releasable_files"] = len([f for f in files if not NON_RELEASE.match(f)])
    info["head_date"] = git(repo, "log", "-1", "--format=%cI", ref)
    vfile, ver = version_file(repo, ref)
    info.update(version_file=vfile, version=ver, changelog=unreleased(repo, ref))
    info["automation"] = sorted(
        ({"ansible-galaxy"} if has(repo, ref, "galaxy.yml") else set())
        | {v for k, v in AUTOMATION.items() if has(repo, ref, k)}
        | ({"release.sh"} if git(repo, "ls-files", "*release.sh") else set())
    )
    info["pr_template"] = any(has(repo, ref, p) for p in (".github/pull_request_template.md", ".github/PULL_REQUEST_TEMPLATE.md", ".github/PULL_REQUEST_TEMPLATE"))
    info["dependabot"] = has(repo, ref, ".github/dependabot.yml")

    if not ver and not tag:
        verdict = "NO-VERSION"
    elif not tag:
        verdict = "NO-TAGS"
    elif ver and ver.lstrip("v") != tag.lstrip("v") and not _is_next(tag, ver):
        verdict = "MISMATCH"
    elif info.get("releasable_files", 0) > 0:
        verdict = "RELEASE-DUE"
    else:
        verdict = "OK"
    info["verdict"] = verdict
    return info


def _is_next(tag: str, ver: str) -> bool:
    a = [int(x) for x in SEMVER_TAG.match(tag).groups()]
    m = SEMVER_TAG.match(ver)
    if not m:
        return False
    b = [int(x) for x in m.groups()]
    return b > a  # a bump staged ahead of its tag is normal


def line(i: dict) -> str:
    if i["verdict"] == "ARCHIVED":
        return f"{i['name']}: archived"
    if i["verdict"] == "EXEMPT":
        return f"{'EXEMPT':<11} {i['name']} [{i['remote']}] {i['reason']}"
    since = f", {i['commits_since_tag']} commits since {i['tag']} ({i['tag_date']})" if i.get("tag") else ""
    ver = f"{i['version_file']} {i['version']}" if i.get("version") else "no version file"
    auto = ",".join(i["automation"]) or "manual"
    stale = f"; fetched {i['fetched_days_ago']:.0f}d ago" if (i.get("fetched_days_ago") or 0) > 7 else ""
    return f"{i['verdict']:<11} {i['name']} [{i['remote']}] {ver}{since}; {i['changelog']}; release: {auto}{stale}"


def main(argv: list[str]) -> int:
    fetch = "--fetch" in argv
    as_json = "--json" in argv
    one = "--one" in argv
    paths = [Path(a).expanduser() for a in argv if not a.startswith("--")]
    if one:
        if not paths:
            return 0
        top = git(paths[0], "rev-parse", "--show-toplevel")
        if not top:
            return 0
        i = audit(Path(top))
        if i["verdict"] in ("RELEASE-DUE", "NO-TAGS", "MISMATCH"):
            print(f"[repo-release] {line(i)}.")
        return 0
    if not paths and not config().get("roots"):
        print(f"no repo paths given and no roots in {config_path()}; copy templates/config.example.json there", file=sys.stderr)
        return 2
    repos = paths or discover()
    results = [audit(r, fetch) for r in repos]
    if not paths and "--all" not in argv:
        results = [i for i in results if i.get("remote") == "(no remote)" or owned(i.get("remote", ""))]
        newest: dict = {}
        for i in results:  # one row per remote: the clone with the newest default-branch commit
            key = i["remote"] if i["remote"] != "(no remote)" else i["path"]
            if key not in newest or (i.get("head_date") or "") > (newest[key].get("head_date") or ""):
                newest[key] = i
        results = list(newest.values())
    if as_json:
        print(json.dumps(results, indent=2))
    else:
        order = {"MISMATCH": 0, "RELEASE-DUE": 1, "NO-TAGS": 2, "NO-VERSION": 3, "OK": 4, "EXEMPT": 5, "ARCHIVED": 6}
        for i in sorted(results, key=lambda x: (order[x["verdict"]], x["name"])):
            print(line(i))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
