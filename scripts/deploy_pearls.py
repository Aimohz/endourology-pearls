#!/usr/bin/env python3
"""Deploy an endourology-pearls-gh-pages.zip into this GitHub Pages repo.

Usage:
    python3 -I scripts/deploy_pearls.py <path/to/endourology-pearls-gh-pages.zip> [--repo DIR] [--commit]

Steps (stops on the first failure, nothing is pushed by this script):
  1. Detect the Pages publishing directory (repo root on `main` unless a
     docs/ folder or gh-pages branch is in use) and `git pull --ff-only`.
  2. Validate the zip (flat structure, allowed file names only) and extract
     it over the publishing directory.
  3. Verify every dayXX.html referenced by index.html exists and that
     .nojekyll is present.
  4. Check `git status` contains only expected files; with --commit, stage
     and commit "Update Endourology Pearls through Day XX".
Push is left to the caller (`git push`) so it can be confirmed first.
"""
import argparse
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ALLOWED = re.compile(r"^(index\.html|\.nojekyll|README\.md|hyperparathyroidism\.html|day\d{2,3}\.html)$")
EXPECTED_CHANGE = ALLOWED  # files the deploy is allowed to touch


def git(repo, *args, check=True):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        sys.exit(f"git {' '.join(args)} failed:\n{r.stdout}{r.stderr}")
    return r.stdout.rstrip("\n")


def fail(msg):
    sys.exit(f"ERROR: {msg}")


def detect_publish_dir(repo):
    branch = git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    remote_branches = git(repo, "ls-remote", "--heads", "origin")
    if "refs/heads/gh-pages" in remote_branches:
        fail("origin has a gh-pages branch; confirm which branch Pages publishes from before deploying.")
    if (repo / "docs" / "index.html").exists():
        if (repo / "index.html").exists():
            fail("both /index.html and /docs/index.html exist; confirm the Pages source folder.")
        return branch, repo / "docs"
    if not (repo / "index.html").exists():
        fail("no index.html at repo root or docs/; cannot tell where Pages publishes from.")
    return branch, repo


def day_num(name):
    m = re.match(r"day(\d+)\.html$", name)
    return int(m.group(1)) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("zip")
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--commit", action="store_true")
    a = ap.parse_args()
    repo = Path(a.repo).resolve()
    zpath = Path(a.zip).resolve()

    # 1. source + pull
    branch, pub = detect_publish_dir(repo)
    if git(repo, "status", "--porcelain"):
        fail("working tree is not clean before deploy:\n" + git(repo, "status", "--short"))
    git(repo, "pull", "--ff-only")
    print(f"[1] Pages source: branch '{branch}', folder '/{pub.relative_to(repo) if pub != repo else ''}' (pulled)")

    # 2. validate + extract
    with zipfile.ZipFile(zpath) as z:
        names = [n for n in z.namelist() if not n.endswith("/")]
        bad = [n for n in names if "/" in n or "\\" in n or not ALLOWED.match(n)]
        if bad:
            fail(f"zip is not flat or has unexpected files: {bad}")
        for req in ("index.html", ".nojekyll"):
            if req not in names:
                fail(f"zip is missing {req}")
        before = {n: (pub / n).read_bytes() if (pub / n).exists() else None for n in names}
        for n in names:
            (pub / n).write_bytes(z.read(n))
    added = sorted([n for n in names if before[n] is None], key=lambda n: (day_num(n) or 0, n))
    updated = sorted([n for n in names if before[n] is not None and before[n] != (pub / n).read_bytes()],
                     key=lambda n: (day_num(n) or 0, n))
    print(f"[2] Extracted {len(names)} files into {pub}")

    # 3a. repair PEARLS entries that have no "url" (the generator sometimes drops it,
    #     which makes the portal load "undefined" and 404)
    index = (pub / "index.html").read_text(encoding="utf-8")
    m = re.search(r"const PEARLS = (\[.*?\]);", index, re.S)
    if not m:
        fail("could not find the PEARLS list in index.html")
    pearls = json.loads(m.group(1))
    repaired = []
    for p in pearls:
        if not p.get("url"):
            target = f"{p['id']}.html"
            if not (pub / target).exists():
                fail(f"PEARLS entry '{p['id']}' has no url and {target} does not exist")
            pat = re.compile(r'("id"\s*:\s*"%s"\s*,)' % re.escape(p["id"]))
            if len(pat.findall(index)) != 1:
                fail(f"cannot safely repair url for '{p['id']}'")
            index = pat.sub(lambda mm: mm.group(1) + ' "url": "%s",' % target, index)
            repaired.append(p["id"])
    # 3b. sync the hardcoded counts (shown before the page's JS runs) with the real total
    n = len(pearls)
    synced = re.sub(r'(<span id="count-label">).*?(</span>)', rf"\g<1>{n} of {n} briefs\g<2>", index, count=1)
    synced = re.sub(r"\b0 / \d+ Read\b", f"0 / {n} Read", synced, count=1)
    if synced != index:
        index = synced
        repaired.append(f"counts -> {n}")
    if repaired:
        (pub / "index.html").write_text(index, encoding="utf-8")
        print(f"[3a] Repaired index.html: {', '.join(repaired)}")
    pearls = json.loads(re.search(r"const PEARLS = (\[.*?\]);", index, re.S).group(1))
    no_file = [p["id"] for p in pearls if not (pub / p["url"]).exists()]
    if no_file:
        fail(f"PEARLS entries point to missing files: {no_file}")

    # 3. verify links
    refs = sorted(set(re.findall(r"day\d{2,3}\.html", index)) | set(re.findall(r'"url":\s*"([^"]+\.html)"', index)))
    missing = [r for r in refs if not (pub / r).exists()]
    if missing:
        fail(f"index.html references missing files: {missing}")
    if not (pub / ".nojekyll").exists():
        fail(".nojekyll missing")
    print(f"[3] All {len(refs)} pages referenced by index.html exist; .nojekyll present")

    # 4. status check + commit
    status = git(repo, "status", "--porcelain", "--untracked-files=all").splitlines()
    unexpected = [s for s in status if not EXPECTED_CHANGE.match(Path(s[3:].strip('"')).name)
                  or Path(s[3:].strip('"')).parent != pub.relative_to(repo)]
    if unexpected:
        fail("unexpected changes in git status:\n" + "\n".join(unexpected))
    if not status:
        print("[4] No changes; the site is already up to date.")
        return
    max_day = max(day_num(n) for n in names if day_num(n))
    msg = f"Update Endourology Pearls through Day {max_day:02d}"
    print("[4] git status OK:\n  " + "\n  ".join(status))
    print("ADDED: " + (", ".join(added) or "none"))
    print("UPDATED: " + (", ".join(updated) or "none"))
    if a.commit:
        git(repo, "add", "--", *[str((pub / n).relative_to(repo)) for n in names])
        git(repo, "commit", "-m", msg)
        print(f"COMMITTED: {git(repo, 'rev-parse', 'HEAD')}  \"{msg}\"")
    else:
        print(f"Dry run. Would commit: \"{msg}\"")


if __name__ == "__main__":
    main()
