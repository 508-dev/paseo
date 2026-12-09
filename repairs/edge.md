# Repair the edge patch stack

Upstream commit: . Distribution inputs: .
Failed run: https://github.com/508-dev/paseo/actions/runs/48367568848

Reproduce each platform independently in a clean checkout of getpaseo/paseo at this commit:

~~~sh
python3 scripts/compose.py /path/to/paseo 29ef707b628d8aee671e0ac2c47484dd31a2e1ec linux
python3 scripts/compose.py /path/to/paseo 29ef707b628d8aee671e0ac2c47484dd31a2e1ec mac
~~~

Preserve shipped upstream behavior and the remaining patch intent. Publish reviewed port heads, add a dated ports/*.json entry, and run the candidate on this PR. Close this repair after a passing candidate is published.

### linux

docs/glossary.md
packages/app/e2e/browser/command-center-archive-directory-workspace.spec.ts
packages/app/e2e/browser/sidebar-reorder.spec.ts
packages/app/e2e/support/helpers/local-desktop-host.ts
packages/app/src/agent-stream/view.tsx
packages/app/src/command-center/command-center.tsx
packages/app/src/command-center/sections.test.ts
packages/app/src/command-center/sections.ts
packages/app/src/components/left-sidebar.tsx
packages/app/src/components/sidebar-workspace-list.tsx
packages/app/src/components/sidebar/sidebar-status-list.tsx
packages/app/src/composer/index.tsx
packages/app/src/git/diff-pane.tsx
packages/app/src/runtime/replica-cache/index.test.ts
packages/app/src/screens/workspace/workspace-header-menu.tsx
packages/app/src/screens/workspace/workspace-screen.tsx
packages/app/src/types/stream.test.ts
packages/cli/src/commands/workspace/ls.test.ts
packages/client/src/daemon-client-core.ts
packages/protocol/src/messages.ts
packages/server/src/server/agent/agent-manager.test.ts
packages/server/src/server/agent/agent-manager.ts
packages/server/src/server/agent/agent-messages/delivery.ts
packages/server/src/server/agent/agent-projections.ts
packages/server/src/server/agent/plugin-provider.test.ts
packages/server/src/server/agent/providers/claude/agent.ts
packages/server/src/server/agent/providers/codex-app-server-agent.ts
packages/server/src/server/session.ts
U packages/app/src/screens/workspace/workspace-header-menu.tsx
U packages/app/src/screens/workspace/workspace-screen.tsx
U packages/app/src/types/stream.test.ts
U packages/cli/src/commands/workspace/ls.test.ts
U packages/client/src/daemon-client-core.ts
U packages/protocol/src/messages.ts
U packages/server/src/server/agent/agent-manager.test.ts
U packages/server/src/server/agent/agent-manager.ts
U packages/server/src/server/agent/agent-messages/delivery.ts
U packages/server/src/server/agent/agent-projections.ts
U packages/server/src/server/agent/plugin-provider.test.ts
U packages/server/src/server/agent/providers/claude/agent.ts
U packages/server/src/server/agent/providers/codex-app-server-agent.ts
U packages/server/src/server/session.ts
Traceback (most recent call last):
  File "/home/runner/work/paseo/paseo/scripts/compose.py", line 61, in <module>
    compose(args.checkout, args.target, args.platform)
  File "/home/runner/work/paseo/paseo/scripts/compose.py", line 48, in compose
    run(directory, "apply", "--3way", "--index", "--whitespace=nowarn", "-", input=diff)
  File "/home/runner/work/paseo/paseo/scripts/compose.py", line 14, in run
    return subprocess.run(["git", "-C", directory, *args], check=True, **kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/lib/python3.12/subprocess.py", line 571, in run
    raise CalledProcessError(retcode, process.args,
subprocess.CalledProcessError: Command '['git', '-C', PosixPath('/home/runner/work/paseo/paseo/src-linux'), 'apply', '--3way', '--index', '--whitespace=nowarn', '-']' returned non-zero exit status 1.

### mac

docs/glossary.md
packages/app/e2e/browser/command-center-archive-directory-workspace.spec.ts
packages/app/e2e/browser/sidebar-reorder.spec.ts
packages/app/e2e/support/helpers/local-desktop-host.ts
packages/app/src/agent-stream/view.tsx
packages/app/src/command-center/command-center.tsx
packages/app/src/command-center/sections.test.ts
packages/app/src/command-center/sections.ts
packages/app/src/command-center/workspace-registration.tsx
packages/app/src/components/left-sidebar.tsx
packages/app/src/components/sidebar-workspace-list.tsx
packages/app/src/components/sidebar/sidebar-status-list.tsx
packages/app/src/composer/index.tsx
packages/app/src/git/diff-pane.tsx
packages/app/src/hooks/use-sidebar-workspaces-list.ts
packages/app/src/hosts/add-host/index.tsx
packages/app/src/hosts/add-host/internal/model.test.ts
packages/app/src/panels/agent-tracks.tsx
packages/app/src/runtime/replica-cache/index.test.ts
packages/app/src/screens/workspace/workspace-header-menu.tsx
packages/app/src/screens/workspace/workspace-screen.tsx
packages/app/src/types/stream.test.ts
packages/cli/src/commands/workspace/ls.test.ts
packages/client/src/daemon-client-core.ts
packages/client/src/daemon-client.test.ts
packages/protocol/src/messages.ts
packages/server/src/server/agent/agent-manager.test.ts
packages/server/src/server/agent/agent-manager.ts
packages/server/src/server/agent/agent-messages/delivery.ts
packages/server/src/server/agent/agent-projections.ts
packages/server/src/server/agent/agent-run-state.test.ts
packages/server/src/server/agent/agent-sdk-types.ts
packages/server/src/server/agent/background-work/index.ts
packages/server/src/server/agent/change-request-watches/index.ts
packages/server/src/server/agent/plugin-provider.test.ts
packages/server/src/server/agent/provider-registry.ts
packages/server/src/server/agent/providers/claude/agent.ts
packages/server/src/server/agent/providers/codex-app-server-agent.test.ts
packages/server/src/server/agent/providers/codex-app-server-agent.ts
packages/server/src/server/agent/providers/codex/app-server-transport.ts
packages/server/src/server/agent/providers/codex/test-utils/fake-app-server.ts
packages/server/src/server/session.ts
packages/server/src/services/gitlab-service.test.ts
U packages/server/src/server/agent/agent-projections.ts
U packages/server/src/server/agent/agent-run-state.test.ts
U packages/server/src/server/agent/agent-sdk-types.ts
U packages/server/src/server/agent/background-work/index.ts
U packages/server/src/server/agent/change-request-watches/index.ts
U packages/server/src/server/agent/plugin-provider.test.ts
U packages/server/src/server/agent/provider-registry.ts
U packages/server/src/server/agent/providers/claude/agent.ts
U packages/server/src/server/agent/providers/codex-app-server-agent.test.ts
U packages/server/src/server/agent/providers/codex-app-server-agent.ts
U packages/server/src/server/agent/providers/codex/app-server-transport.ts
U packages/server/src/server/agent/providers/codex/test-utils/fake-app-server.ts
U packages/server/src/server/session.ts
U packages/server/src/services/gitlab-service.test.ts
Traceback (most recent call last):
  File "/home/runner/work/paseo/paseo/scripts/compose.py", line 61, in <module>
    compose(args.checkout, args.target, args.platform)
  File "/home/runner/work/paseo/paseo/scripts/compose.py", line 48, in compose
    run(directory, "apply", "--3way", "--index", "--whitespace=nowarn", "-", input=diff)
  File "/home/runner/work/paseo/paseo/scripts/compose.py", line 14, in run
    return subprocess.run(["git", "-C", directory, *args], check=True, **kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/usr/lib/python3.12/subprocess.py", line 571, in run
    raise CalledProcessError(retcode, process.args,
subprocess.CalledProcessError: Command '['git', '-C', PosixPath('/home/runner/work/paseo/paseo/src-mac'), 'apply', '--3way', '--index', '--whitespace=nowarn', '-']' returned non-zero exit status 1.
