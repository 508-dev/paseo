# 508-dev builds of Paseo

Community Linux and macOS builds of [Paseo](https://github.com/getpaseo/paseo). The official iOS and Android apps can connect to the patched daemon. Host changes are available to compatible clients. New built-in screens ship with the matching web or desktop build. The release includes a pinned [508-dev plugin collection](https://github.com/508-dev/paseo-plugins) installer. Run `bash paseo-plugins list` to see its inputs or `bash paseo-plugins install` to install them on the selected host.

## Choose an update source

| Source | Follows | Install or update |
| --- | --- | --- |
| Official | Paseo's own releases and updater | [Official downloads](https://paseo.sh/download) |
| 508 stable | Official stable Git tags plus the reviewed patch set | [Community releases](https://github.com/508-dev/paseo/releases) or `ghcr.io/508-dev/paseo:stable` |
| 508 edge | Upstream main plus the reviewed patch set | Releases marked `edge-` or `ghcr.io/508-dev/paseo:edge` |

Run `scripts/paseo-updates use official`, `use stable`, or `use edge` to save your preferred download source. Run `scripts/paseo-updates` to print the release URL. The selector uses GitHub CLI. The community daemon directs in-app update requests here so an official npm update cannot replace the patched host. Switching installations is explicit. Back up the daemon home before changing versions, especially when moving from edge to stable.

**Mac** · Download the Apple Silicon (arm64) or Intel (x64) ZIP and verify it against SHA256SUMS. These builds use ad-hoc signatures and have no Apple notarization. Managed Macs may require administrator approval. Quit the old desktop app before replacing it. Community packages point Electron's update provider at 508-dev and use manual replacement. To switch back, install the official desktop app.

**Linux** · Choose the architecture-specific package archive, verify its checksum, extract it, and install the enclosed workspace tarballs together with `npm install --prefix /your/chosen/install/path ./*.tgz`. Run the resulting `node_modules/.bin/paseo`. The server pack includes the matching web UI. You can also use the multi-platform container and the [upstream Docker instructions](https://github.com/getpaseo/paseo/blob/main/docs/docker.md) with the 508-dev image name. If the registry does not allow anonymous pulls, the public release includes the tested container images as downloads. Use `docker load -i image-amd64.tar.gz` or the arm64 archive. Container agent CLIs and your host credentials are separate.

## Show account usage with a resource-limit wrapper

If your Claude Code or Codex command is a wrapper, Paseo normally skips its local subscription login: the wrapper could select a different account. On 508 builds that include this patch, you can opt in for a wrapper you control that preserves the provider's normal login. Set the corresponding variable **in the daemon service environment** to the exact absolute executable path in your provider configuration. For example:

```ini
PASEO_508_CLAUDE_USAGE_WRAPPER=/opt/paseo/bin/claude-safe
PASEO_508_CODEX_USAGE_WRAPPER=/opt/paseo/bin/codex-safe
```

Set either or both. Leave them unset for wrappers that change credentials, endpoints, or profiles. Paths are literal: no tilde, glob, or basename matching. Setting these in a chat or a provider's launch environment does not opt in. Account-switching flags and auth overrides still suppress local subscription usage.

At your next planned daemon restart, with **Check usage** enabled, compare `paseo usage ls` with `paseo usage ls --agent <agent-id>` for an active agent on that host. Its account should appear in Usage and in that agent's context circle without pinning anything to the sidebar.

## Feature previews

Run `bash paseo-plugins previews` for the exact optional installation commands for [remote-browser device presets](https://github.com/508-dev/paseo-plugins/pull/54), [Try two ways](https://github.com/508-dev/paseo-plugins/pull/55), and [Office document previews](https://github.com/508-dev/paseo-plugins/pull/56). Each feature can be installed independently from its review commit.

## How releases work

GitHub Actions checks upstream main and stable tags every six hours. Each release names the upstream and distribution commits and includes the exact Linux and macOS inputs. Each release also attaches a compressed source patch per platform. Check SHA256SUMS, check out the upstream commit named in the manifest, then run `gzip -dc source-linux.patch.gz | git apply --index` (or use `source-mac.patch.gz`). Compare `git write-tree` to the recorded tree ID. This path also works if one of the original PR branches is later removed.

The initial patch sets come from [Linux #30](https://github.com/michaelmwu/paseo/pull/30) and [macOS #29](https://github.com/michaelmwu/paseo/pull/29). The watcher also picks up stable tags made between checks. Beta and desktop-only tags are outside the stable track.

CI uses the standard public Linux and macOS runners. It checks patch composition, serves the web bundle from each native Linux image, runs a mock Codex browser flow, and exercises the packaged Mac app on both architectures. The official release CLI connects to the packaged Linux daemon and uses its mock provider in a separate container to send and read messages, reconnect to a pending approval, approve it, and stop an active turn. Successful artifacts are published together. A failed candidate leaves the previous downloads available. Real provider sign-in and physical-phone journeys require a separate QA pass.

Stable and edge candidates run focused transport, message-delivery, and OpenCode bridge regression cases against each platform's composed source on Ubuntu. The pinned 0.20.2 preview retains its existing QA gate.

## Resolve a patch conflict

Run `python3 scripts/compose.py /path/to/clean/upstream-worktree FULL_UPSTREAM_SHA linux` or use `mac`. The command stages the patch or leaves Git's conflicts in that disposable checkout. It prints the source and resulting tree IDs on success.

Composition uses an exact target pin when available. Otherwise it takes the reviewed ancestor with the fewest parent links to the target. Equal distances favor the entry loaded later, with dated port files loaded in filename order.

A compose conflict or a failed QA check on a release candidate opens a draft repair PR with the candidate, failed stage, run link, and reproduction instructions. The watcher uses the explicit QA steps for this decision. On a host with a configured Paseo daemon, run `scripts/repair-agent v0.20.3 codex/gpt-6.2-sol` (or pass your configured Claude provider/model). For automatic dispatch, invoke `scripts/repair-agent pending PROVIDER/MODEL` periodically from a trusted clone on your agent host. It starts at most one agent per bot-created repair PR, even when polling overlaps. An ambiguous send is held for manual inspection. The GitHub runner needs no provider credentials.

The agent gets an isolated distribution worktree and proposes a repair there. Add reviewed source commit IDs to a dated JSON file under `ports/` using the format in `stacks.json`. Review the behavior that changed and the candidate checks before merging. Release credentials belong to the publish job. Agent and signing credentials are unnecessary for routine builds.

### Run the repair worker on Linux

On a host signed in to GitHub CLI and Paseo, install the user timer from a reviewed checkout of this repository. Choose a provider and model available on that host.

```sh
worker="$HOME/.local/share/paseo-508-repair"
mkdir -p "$worker" "$HOME/.config/paseo-508" "$HOME/.config/systemd/user"
git init --bare "$worker/source.git"
install -m 755 scripts/repair-agent "$worker/repair-agent"
install -m 644 systemd/paseo-508-repair.* "$HOME/.config/systemd/user/"
printf '%s\n' 'PASEO_REPAIR_PROVIDER=antigravity/gemini-4-neon' > "$HOME/.config/paseo-508/repair.env"
systemctl --user daemon-reload
systemctl --user start paseo-508-repair.service
systemctl --user enable --now paseo-508-repair.timer
```

The timer polls every 15 minutes. An empty poll spends no AI quota. Inspect runs with `journalctl --user -u paseo-508-repair.service` and pause polling with `systemctl --user disable --now paseo-508-repair.timer`. You can change the provider in `repair.env` for the next poll. Update the installed script and units from a reviewed revision when the dispatcher changes. GitHub-hosted runners build the packages and publish passing candidates.
