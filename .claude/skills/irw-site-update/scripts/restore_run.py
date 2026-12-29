#!/usr/bin/env python3
"""Put a failed pipeline run's outputs back over a newer checkout.

    python3 restore_run.py ARTIFACT_DIR [--repo DIR] [--base COMMIT]

metadata-pipeline.yml calls this when `resume_from_run` is given. The artifact
is the run's whole metadata/ tree, scripts and hand-edited files included.
Copying all of it over the checkout undid whatever had merged since the run
began: on 2026-12-27 a resume reverted 249 rows of version_manifest.tsv and one
of table_changes.csv, and only a reader of the pull request could have noticed.

So each file is compared with the commit the failed run was made from, and only
what the run itself changed is copied:

    the run left it as it was         -> the checkout's copy stands
    the run changed it, main did not  -> the run's copy is restored
    both changed it, differently      -> stop: neither copy is right on its own

The commit is read from metadata/pipeline_base.txt, which the workflow writes
before the first stage; --base is used when that file is missing (runs from
before it existed). Nothing is written unless every file can be settled.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

BASE_FILE = "pipeline_base.txt"


def git(repo: Path, *args: str) -> bytes:
    return subprocess.run(["git", "-C", str(repo), *args], check=True,
                          capture_output=True).stdout


def base_blobs(repo: Path, base: str) -> dict[str, str]:
    """metadata/-relative path -> blob id at `base`."""
    out = {}
    for entry in git(repo, "ls-tree", "-r", "-z", base, "--", "metadata/").split(b"\0"):
        if entry:
            meta, path = entry.split(b"\t", 1)
            out[path.decode()[len("metadata/"):]] = meta.split()[2].decode()
    return out


def blob_ids(repo: Path, files: list[Path]) -> list[str]:
    """Blob id of each file's bytes as they are (no line-ending filters)."""
    if not files:
        return []
    done = subprocess.run(
        ["git", "-C", str(repo), "hash-object", "--no-filters", "--stdin-paths"],
        input="".join(f"{f.resolve()}\n" for f in files).encode(),
        check=True, capture_output=True)
    return done.stdout.decode().split()


def plan(artifact: Path, repo: Path, base: str) -> tuple[list[str], list[str], list[str]]:
    """(restore, kept, conflicts): metadata/-relative paths. `kept` lists files
    main changed and the run did not; files the same everywhere are in none."""
    at_base = base_blobs(repo, base)
    names = sorted(str(p.relative_to(artifact)) for p in artifact.rglob("*")
                   if p.is_file() and "__pycache__" not in p.parts)
    run = dict(zip(names, blob_ids(repo, [artifact / n for n in names])))
    present = [n for n in names if (repo / "metadata" / n).is_file()]
    here = dict(zip(present, blob_ids(repo, [repo / "metadata" / n for n in present])))
    restore, kept, conflicts = [], [], []
    for n in names:
        old, theirs, ours = at_base.get(n), run[n], here.get(n)
        if theirs == ours:
            continue
        if theirs == old:
            kept.append(n)
        elif ours == old:
            restore.append(n)
        else:
            conflicts.append(n)
    return restore, kept, conflicts


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("artifact", type=Path)
    ap.add_argument("--repo", type=Path, default=Path("."))
    ap.add_argument("--base", default="", help=f"used when the artifact has no {BASE_FILE}")
    a = ap.parse_args(argv)

    recorded = a.artifact / BASE_FILE
    base = recorded.read_text().strip() if recorded.is_file() else a.base
    if not base:
        print(f"::error::no {BASE_FILE} in the artifact and no --base given")
        return 1
    try:
        git(a.repo, "cat-file", "-e", base + "^{commit}")
    except subprocess.CalledProcessError:
        print(f"::error::the failed run's commit {base} is not in this checkout")
        return 1

    restore, kept, conflicts = plan(a.artifact, a.repo, base)
    # Written by the workflow for this run, never carried over from the last one.
    restore, kept, conflicts = ([n for n in names if n != BASE_FILE]
                                for names in (restore, kept, conflicts))
    if conflicts:
        print("::error::changed both by the run being resumed and on main since: "
              + ", ".join(conflicts) + ". Nothing restored; dispatch a full run instead.")
        return 1
    for n in restore:
        dest = a.repo / "metadata" / n
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(a.artifact / n, dest)
    print(f"Base commit of the resumed run: {base}")
    print(f"Restored {len(restore)} file(s) the run had written.")
    if kept:
        print(f"Kept main's newer copy of {len(kept)} file(s): " + ", ".join(kept))
    return 0


if __name__ == "__main__":
    sys.exit(main())
