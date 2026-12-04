# 0004. Pin third-party GitHub Actions by full commit SHA

- **Status:** accepted
- **Date:** 2026-12-04

## Plain-language summary

Our automated checks on GitHub rely on small tools written by other people, called "actions".
Each one is usually referenced by a version label such as `v7`, but the author, or an attacker
who takes over their account, can move that label to different code at any time, and our checks
would then run it without anyone noticing. We reference every action by its commit fingerprint
(a "SHA") instead: it identifies one exact piece of code and can never be changed afterwards.
The price is that updates no longer happen on their own: someone, or later a bot, has to bump
the fingerprint.

## Context

Continuous integration (issue #5) uses three actions: `actions/checkout`, `astral-sh/setup-uv`
and `go-task/setup-task`. An action is third-party code that runs inside our CI job, with access
to the repository and to the job's GitHub token: the CI equivalent of a Composer package executed
during a build.

A git tag is only a movable pointer. In March 2025 the `tj-actions/changed-files` action was
compromised (CVE-2025-30066): the attacker rewrote its existing version tags to point at
malicious code, and every workflow referencing a tag such as `@v35` ran it on its next build,
without any change on its own side.

The ecosystem has been reacting:

- GitHub's security hardening guide states that pinning to a full-length commit SHA is the only
  way to use an action as an immutable release.
- `astral-sh/setup-uv` stopped publishing major and minor tags (`@v8`, `@v8.0`) from v8.0.0 on,
  for this exact reason. `@v10` does not exist; only exact versions such as `@v10.4.2` do.
- GitHub now offers "immutable releases", whose tags cannot be moved. Each publisher has to
  opt in, though, and from a workflow file we cannot tell which ones have.

## Options considered

### Option A: major version tag (`@v7`)

The usual style in documentation and tutorials. **Pros:** short and readable; bug fixes and
security patches arrive without any action on our side. **Cons:** the tag can be moved to any
code, which is exactly the tj-actions attack; it is no longer even possible for `setup-uv`.

### Option B: exact version tag (`@v7.0.1`)

**Pros:** readable; it names one release. **Cons:** a tag can still be deleted and recreated
unless the publisher uses immutable releases, which varies from one action to another and is
invisible from our side. Updates become manual.

### Option C: full commit SHA, with the version in a comment

`uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1`

**Pros:** a SHA identifies the content itself and cannot be rewritten, whatever the publisher
does; this is GitHub's own recommendation. The comment keeps it readable, and update bots
(Dependabot, Renovate) maintain the SHA and the comment together. **Cons:** long, opaque lines;
updates are manual until a bot does them; looking up a SHA takes one extra step (resolve the tag
to its commit, not to an annotated tag object).

## Decision

Option C, for **every** action, including the ones published by GitHub (`actions/*`): one
rule, with no exceptions to remember.

- A SHA is always the full 40-character commit SHA, followed by a `# vX.Y.Z` comment naming the
  release it comes from.
- To find it: `gh api repos/<owner>/<repo>/commits/<tag> --jq .sha`. This resolves annotated
  and lightweight tags alike to their commit.

## Consequences

- Any new action in a workflow must follow this rule; reviewers can point to this ADR.
- Action updates are manual for now. A follow-up issue adds Dependabot with the
  `github-actions` ecosystem, which opens pull requests that bump the SHA and its comment
  together.
- A pinned SHA protects against a *future* compromise of a tag, not against a version that was
  already malicious when we pinned it. Updates should still be reviewed: read the release notes
  before merging a bump.
- The same reasoning will apply to Docker images from phase 2 (`postgres:17` is a movable tag
  too). That decision belongs to the ADR that introduces `compose.yaml`, not to this one.
