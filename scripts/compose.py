"""Reconstruct the reviewed platform delta on a pinned official source checkout."""
import argparse
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SHA = re.compile(r"[0-9a-f]{40}")
FORK = "https://github.com/michaelmwu/paseo.git"


def run(directory, *args, **kwargs):
    return subprocess.run(["git", "-C", directory, *args], check=True, **kwargs)


def apply_delta(directory, entry):
    for key in ("base", "head"):
        source = entry[key]
        if not SHA.fullmatch(source):
            raise ValueError(f"Expected a full {key} commit ID")
        if subprocess.run(["git", "-C", directory, "cat-file", "-e", source],
                          stderr=subprocess.DEVNULL).returncode:
            run(directory, "fetch", "--no-tags", "--depth=1", FORK, source)
    diff = run(directory, "diff", "--binary", "--full-index", entry["base"], entry["head"],
               capture_output=True).stdout
    if diff:
        run(directory, "apply", "--3way", "--index", "--whitespace=nowarn", "-", input=diff)


def select_entry(directory, target, entries):
    # Exact pins and equal-distance candidates keep the existing later-entry precedence.
    preferred = list(reversed(entries))
    for entry in preferred:
        if entry["base"] == target:
            return entry

    # Topological order visits every child before its parents, so each commit's distance
    # is final when visited. Rev-list stays within the target's ancestry.
    distances = {target: 0}
    history = run(directory, "rev-list", "--topo-order", "--parents", target,
                  capture_output=True, text=True).stdout
    for line in history.splitlines():
        commit, *parents = line.split()
        distance = distances[commit] + 1
        for parent in parents:
            if parent not in distances or distance < distances[parent]:
                distances[parent] = distance

    eligible = (entry for entry in preferred if entry["base"] in distances)
    return min(eligible, key=lambda entry: distances[entry["base"]], default=None)


def compose(directory, target, platform):
    directory = Path(directory).resolve()
    if not SHA.fullmatch(target):
        raise ValueError("Expected a full upstream commit ID")
    head = run(directory, "rev-parse", "HEAD", capture_output=True, text=True).stdout.strip()
    if head != target or run(directory, "status", "--porcelain", capture_output=True).stdout:
        raise ValueError("Use a clean checkout at the exact upstream target")
    default = json.loads((ROOT / "stacks.json").read_text())[platform]
    entries = [default]
    for file in sorted((ROOT / "ports").glob("*.json")):
        entry = json.loads(file.read_text()).get(platform)
        if entry:
            entries.append(entry)
    for entry in entries:
        if not all(SHA.fullmatch(entry[k]) for k in ("base", "head")):
            raise ValueError("Source inputs must be full commit IDs")
    entry = select_entry(directory, target, entries)
    if entry is None:
        raise ValueError(f"No reviewed {platform} base in the history of {target}; port required")
    apply_delta(directory, entry)
    features = json.loads((ROOT / "features.json").read_text())
    additional = [features[name] for name in entry.get("features", [])]
    for feature in additional:
        apply_delta(directory, feature)
    for patch in sorted((ROOT / "patches").glob("*.patch")):
        run(directory, "apply", "--index", str(patch))
    tree = run(directory, "write-tree", capture_output=True, text=True).stdout.strip()
    print(json.dumps({"upstream":target, "platform":platform, "tree":tree, "additional":additional, **entry}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout")
    parser.add_argument("target")
    parser.add_argument("platform", choices=("linux", "mac"))
    args = parser.parse_args()
    compose(args.checkout, args.target, args.platform)
