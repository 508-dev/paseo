"""Find the main tip and every new official stable tag since the initial port."""
import json
import os
import re
import subprocess

UPSTREAM = "https://github.com/getpaseo/paseo.git"
STABLE = re.compile(r"refs/tags/v(\d+)\.(\d+)\.(\d+)(\^\{\})?$")
FLOOR = (0, 20, 2)


def candidates(lines):
    tags = {}
    main = None
    for line in lines.splitlines():
        sha, ref = line.split()
        if ref == "refs/heads/main":
            main = sha
        match = STABLE.fullmatch(ref)
        if match:
            version = tuple(map(int, match.groups()[:3]))
            if version >= FLOOR and (match[4] or version not in tags):
                tags[version] = sha
    if not main or not tags:
        raise ValueError("Missing main or stable tags")
    stable = [{"name": "v" + ".".join(map(str, v)), "sha": tags[v]} for v in sorted(tags)]
    return [*stable, {"name":"edge", "sha":main}]


def main():
    refs = subprocess.check_output(["git", "ls-remote", UPSTREAM, "refs/heads/main",
                                    "refs/tags/v*"], text=True)
    existing = subprocess.check_output(["gh", "release", "list", "--repo", "508-dev/paseo",
                                        "--limit", "1000", "--json", "tagName,isDraft"], text=True)
    published = {r["tagName"] for r in json.loads(existing) if not r["isDraft"]}
    # A manifest change can rebuild the latest stable and edge. Older successful
    # releases stay immutable. Keep the first release from each older tag.
    wanted = candidates(refs)
    for item in wanted:
        item["id"] = f'{item["name"]}-{item["sha"][:12]}-{os.environ["GITHUB_SHA"][:12]}'
    pending = [i for i in wanted if i["id"] not in published and
               (i in wanted[-2:] or not any(tag.startswith(i["name"]+"-") for tag in published))]
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        print("matrix="+json.dumps({"include":pending}, separators=(",",":")), file=output)
        print("pending="+str(bool(pending)).lower(), file=output)


if __name__ == "__main__":
    main()
