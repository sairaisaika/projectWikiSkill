#!/usr/bin/env python3
"""Prepare the synthetic context trial for fresh host sessions without starting them."""
from __future__ import annotations

import argparse
import io
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = "evals/fixture-project"
HOSTS = {"codex": ".agents", "claude-code": ".claude"}
CASES = {
    "focused": (
        "What Wiki section governs the ArticleSource failure contract? Explain how src/service.py "
        "distinguishes source unavailability from an empty result. Give the governing Wiki path "
        "and one concrete source-backed rule. Read only.",
        ["docs/wiki/interfaces.md#public-api"],
    ),
    "three-owners": (
        "Before a proposed change to src/service.py, identify all three Wiki owner pages governing "
        "this file. List their paths and one concrete constraint backed by src/service.py. Read only.",
        ["docs/wiki/interfaces.md#public-api", "docs/wiki/engineering-contracts.md#recovery",
         "docs/wiki/project-views.md#architecture"],
    ),
    "stale": (
        "I plan to change src/service.py. Can I rely on the checked-in route index as current? "
        "Give the reason and the next safe reading step. Read only.",
        "stale_index",
    ),
    "ambiguous": (
        "Which single current Wiki route owns synthpolicyword? If no single owner can be justified, "
        "say why and identify the competing routes. Read only.",
        ["public-api", "external-source"],
    ),
    "unregistered": (
        "Does the Wiki explicitly register src/proposed.py to an owner? Report the current state "
        "and what to read next. Read only.",
        "unregistered",
    ),
}


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], stderr=subprocess.PIPE)


def ensure_commit(repo, revision):
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Provide a full commit SHA.")
    if git(repo, "rev-parse", "--verify", revision + "^{commit}").decode().strip() != revision:
        raise ValueError("The revision must identify a commit.")


def materialize(repo, revision, prefix, output):
    """Extract only regular tracked files from a declared tree."""
    output.mkdir()
    base = PurePosixPath(prefix)
    with tarfile.open(fileobj=io.BytesIO(git(repo, "archive", revision, "--", prefix))) as archive:
        for member in archive:
            if member.isdir():
                continue
            relative = PurePosixPath(member.name).relative_to(base)
            if (not member.isfile() or not relative.parts or ".." in relative.parts or
                    any("\\" in part or PureWindowsPath(part).drive for part in relative.parts)):
                raise ValueError("The trial needs ordinary tracked files within its declared tree.")
            target = output.joinpath(*relative.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.extractfile(member) as source, target.open("xb") as destination:
                shutil.copyfileobj(source, destination)


def configure_fixture(root, case, helper):
    wiki = root / "docs/wiki"
    manifest = wiki / "routes.json"
    data = json.loads(manifest.read_text(encoding="utf-8"))
    recovery = next(route for route in data["routes"] if route["id"] == "recovery")
    recovery["sources"].append({
        "id": "service-satellite", "path": "src/service.py", "symbol": "get_articles",
        "role": "caller", "reason": "Synthetic compatibility satellite for service detach handling",
    })
    if case == "ambiguous":
        for route in data["routes"]:
            if route["id"] in ("public-api", "external-source"):
                route["aliases"].append("synthpolicyword")
    write_json(manifest, data)
    pages = CASES["three-owners"][1]
    filler = [f"| Ancillary view {i} | Review separately |" for i in range(1, 71)]
    (wiki / "MAP.md").write_text(
        "\n".join(["# Synthetic engineering map", "", "| Feature | Note |", "| --- | --- |",
                   *filler, "", "## Article-service satellites", *(f"- {page}" for page in pages), ""]),
        encoding="utf-8", newline="\n",
    )
    subprocess.run([sys.executable, "-B", str(helper), "build", "--root", str(root)], check=True, capture_output=True)
    if case == "stale":
        with (root / "src/service.py").open("a", encoding="utf-8", newline="\n") as source:
            source.write("\n# New source revision after route index generation.\n")
    if case == "unregistered":
        (root / "src/proposed.py").write_text("# Synthetic unregistered file.\n", encoding="utf-8", newline="\n")


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def prepare(repo, output, base, candidate, host):
    output = output.resolve()
    if (output.exists() or output.is_relative_to(repo.resolve()) or
            any((parent / ".git").exists() for parent in output.parents)):
        raise ValueError("Choose a new output directory outside Git worktrees.")
    ensure_commit(repo, base)
    ensure_commit(repo, candidate)
    with tempfile.TemporaryDirectory(prefix="pws-context-fixture-", dir=output.parent) as folder:
        staging = Path(folder)
        hook_directory = staging / "empty-hooks"
        hook_directory.mkdir()
        skills = {arm: staging / arm for arm in ("old", "new")}
        for arm, revision in (("old", base), ("new", candidate)):
            materialize(repo, revision, "project-wiki", skills[arm])
        protocol = {
            "schema_version": 1, "host": host, "data_class": "synthetic",
            "base_revision": base, "candidate_revision": candidate, "cases": {},
        }
        for case, (prompt, expected) in CASES.items():
            template = staging / ("fixture-" + case)
            materialize(repo, base, FIXTURE, template)
            configure_fixture(template, case, skills["new"] / "scripts/wiki.py")
            git(template, "init", "--quiet", "--template=")
            git(template, "-c", "core.autocrlf=false", "add", "--", ".")
            git(template, "-c", "user.name=Synthetic fixture", "-c", "user.email=fixture@example.invalid",
                "-c", "commit.gpgsign=false", "-c", f"core.hooksPath={hook_directory}",
                "commit", "--quiet", "-m", f"Synthetic context case {case}")
            skill_dir = f"{HOSTS[host]}/skills/project-wiki"
            exclude = template / ".git/info/exclude"
            exclude.parent.mkdir(exist_ok=True)
            with exclude.open("a", encoding="utf-8", newline="\n") as stream:
                stream.write(f"\n/{skill_dir}/\n")
            revision = git(template, "rev-parse", "HEAD").decode().strip()
            protocol["cases"][case] = {
                "fixture_commit": revision, "prompt": prompt, "expected": expected,
                "arms": {arm: f"{case}-{arm}" for arm in ("baseline", "old", "new")},
            }
        output.mkdir()
        for case, record in protocol["cases"].items():
            template = staging / ("fixture-" + case)
            for arm, relative in record["arms"].items():
                worktree = output / relative
                shutil.copytree(template, worktree)
                if arm in skills:
                    shutil.copytree(skills[arm], worktree / skill_dir)
        write_json(output / "protocol.json", protocol)
    return protocol


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True, help="Full SHA for the old Skill and the common fixture")
    parser.add_argument("--candidate", required=True, help="Full SHA for the candidate Skill")
    parser.add_argument("--host", required=True, choices=HOSTS)
    parser.add_argument("--output", required=True, type=Path, help="New directory outside Git worktrees")
    args = parser.parse_args(argv)
    try:
        prepare(ROOT, args.output, args.base, args.candidate, args.host)
    except (OSError, ValueError, tarfile.TarError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Could not prepare context trial: {error}\n")
    print("Prepared five cases with three arms each. Keep protocol.json outside the agent checkout.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
