---
name: fleet-upgrade
description: Upgrade Bend packages that depend on each other through ez (ez, bolt, shake, snap, ezjson, eztoml, ezhttp, ezimg, ezaudio, or any ez-managed Bend repos) to their latest releases, and publish them to the Bend hub, by hash and under their hub names. Two modes, one package (bump its deps, release it, publish it, fix its README, tell its dependents) or the whole fleet (every repo, leaves first, then flake ez pins and [tools.bolt] everywhere, READMEs verified as a plain Bend user). Use it whenever someone asks to bump, upgrade, re-pin, release, or publish Bend packages, update ez pins or flake inputs across repos, get "latest versions of everything", fix README hashes or hub imports, publish under a hub name (name@version), move the fleet to a new bend release, or asks why a hub import 404s or `ez publish` says the package walks drifted, even if they never say "fleet".
---

# Fleet upgrade

A fleet is a set of Bend repos that pin each other. The goal of a run:

1. every package imports the **latest release** of each dependency, by the
   hash that release has on the hub;
2. every release is **published to the hub**, by hash, and under its hub
   name as `<name>@X.Y.Z.0` where the project has one (step 3.6);
3. every hub package carries its **LICENSE** and a **one-line description**;
4. every README leads with the named import (`import <name>@<ver>/main.bend`)
   the hub serves, and every snippet checks for a **plain Bend user** (only
   `bend`, no ez);
5. dev tooling (flake `ez` input, `[tools.bolt]`) points at the latest ez and
   bolt.

Content and tooling are separate on purpose. A package's hub hash is the
walk from its entry: the imported `.bend` and effect files, plus a LICENSE
from each directory that holds a walked file, and (since bend 2.0.40) the
`README.md` beside the entry. `flake.lock`, `ez.toml` tools, any other
README, and files the entry doesn't reach are not part of it. A release
published before 2.0.40 has no README in its hash, so ez 1.14+ hashing that
tag's checkout gets a different hash than the hub serves: depend on it by
hub name (step 3.1), which takes the hub's hash. So "latest" is judged by content: a leaf whose
default branch only moved its `flake.lock` is still at its latest release.
This also breaks the cycle you'd otherwise hit, where ez pins shake by rev
while shake's flake pins ez. Package edges go leaves-first, and tooling is
updated in one final pass.

## Tools in this skill

- `scripts/fleet_graph.py DIR` maps every clone in DIR. It shows each dep's
  tag and hash, whether the hub serves that hash, which deps are stale
  against the latest release, tools and flake pins, unreleased commits, any
  `publish-as` set, and the **release order**. Two lines catch what a run
  otherwise misses: `SHIPPED SINCE vX, NOT RELEASED: <files>` (files the
  entry walks that changed after the latest tag) and `hub <name>@X.Y.Z.0=
  MISSING` (a release that never reached the hub under its name). Run it
  first, before each wave of work, and again at the end.
- `scripts/publish_hash.sh REPO [TAG] [NAME]` shallow-clones the tag and
  publishes it with `$BEND` (the bend the fleet targets), as `NAME@X.Y.Z.0`
  when a hub name is given. It refuses, before any upload, a `[package]` that
  sets `publish-as`/`version`, an entry under `manifest/`, and an entry with
  no LICENSE beside it. It prints the entry's first line (the description)
  and `repo tag 0x… hub=200 named=…`. `EZ=` is only used to fetch locked deps.
- `scripts/readme_hub_check.sh README.md [HASH]` checks each `import 0x…`
  against the hub, then runs every snippet that imports one with
  `bend --check-only`, in an empty HOME with only `bend` on PATH.
  Imports may be by hash or by `<name>@<ver>` (resolved at the hub's
  `/name/<name>@<ver>`). A snippet passes on `ALL PROOFS CHECK`, or on a
  `SOME PROOFS FAIL` whose only error is that defs rely on unsafe or foreign
  code, which since bend 2.0.32 is the verdict on any program that reaches
  an effect.
- `scripts/readme_versions_check.py REPO HUB-NAME` checks that release-please
  keeps the README's versions right: it runs release-please's update rule
  over `README.md` with a made-up version, and fails on a mention of the
  package that is stale or not tracked, on anything else a release would
  rewrite, and on a dependency's version the sources don't use.

## 0. Prepare

- Refresh every clone to its default branch (`git fetch --prune --tags`,
  `checkout`, `merge --ff-only origin/<branch>`; auto mode refuses
  `reset --hard` even on a clean clone). Old local branches and stray
  files are not the state you are upgrading. Ask before discarding someone's
  uncommitted work; move stray files aside rather than deleting them.
- **Check for shipped content nobody released.** `fleet_graph.py` prints a
  `SHIPPED SINCE` line for each repo where a file the entry walks changed
  after the last tag. A `build:`, `chore:` or `refactor:` commit that touched one of them
  changed the package without a release: the 2.0.35/2.0.36 pin PRs moved
  snap's `io_eff` calls, shake's `cli.bend` and eztoml's `main.bend` that
  way, so the hub's latest snap no longer built on the bend its own main
  pinned. The port commit for such a repo is `fix:` (or `feat!:`), so the
  release carries both. Any commit that changes a walked file is `fix:` or
  `feat:`, never `build:`.
- Build the **current ez** (`nix build github:Emerging-Patterns/ez`) and use
  it with the Bend version ez's README names (`bend version`). Every hash in
  this run must come from that pair. An older ez or bend walks packages
  differently (Bend 2.0.27 added LICENSE to the walk), and then the hash ez
  computes disagrees with the one bend uploads.
- Pin bend deliberately. Update only the inputs you mean to: `nix flake
  update ez`, not `nix flake update`, which also moves `bend`. A bend release
  can land in the middle of a run, as 2.0.28 did, with new name rules, a Base
  `Set`, and a new JS effect registration. Moving to a new bend is its own
  pass across the whole fleet, with its own releases. When one ships, test
  what a new user gets. Install it with the official `install.sh` into an
  empty HOME, and run the README checks with that `bend` first on PATH. The
  `vX.Y.Z` tag of bend's flake can still package the previous release
  archive, so it is not a reliable way to get the new bend.
- A new bend can break the tools before the packages. On 2.0.28 neither ez
  1.2.0 nor bolt 1.8.0 built, and every package's CI builds both, while ez and
  bolt import the very packages waiting on that CI. Break the loop in each
  package flake: the `ez` input stops following `bend` and pins
  `inputs.bend.url` to the rev ez's own `flake.lock` records (without a rev,
  nix resolves bend's latest and nothing changes), and `packages.bolt` drops
  `inherit bend`. ez, `ez prove` and `mkLint`'s bolt then run on the old
  bend, and the package's own builds on the new one. Say in the PR that the
  proofs were also run on the new bend by hand, since CI no longer does it.
  The CI then goes green without admin merges, and the tools move to the new
  bend when their own releases do.
- **Read every release note between the fleet's bend and the target**, and
  expect breaks the notes don't call breaking. From 2.0.28 to 2.0.34:
  `IO.args()` starts with the program name (arguments at index 1) and a
  compiled binary passes `--help` through; `TCP.listen`/`UDP.bind` take a
  host; `bend` prints `ALL PROOFS CHECK` / `SOME PROOFS FAIL` (exit 1) and a
  proof whose imports reach `@unsafe` **or user foreign code** (C/JS
  effects, hub imports included) fails; Base lost helpers such as
  `String.eq.fin` and `Nat.mod.fin`, and some Array/U32 helpers changed
  shape. From 2.0.36 to 2.0.38: Base declares `type Event` (`Key`, `Text`,
  `Mouse`, `Move`, `Look`, `Scroll`, `Close`), so a user constructor of one
  of those names is a "duplicate declaration" (ezhttp's public `Body.Text`
  became `Body.Plain`, a breaking rename); `String.eq` is
  `Cmp.is_eq(String.order.go(a, b, EQ{}))`, so every string-equality lemma
  is re-proved over `order.go`; `List.any/all/contains/find` short-circuit
  through `*.if` helpers and `String.starts_with.if(s, p, b)` became
  `String.starts_with.go.if(p, s, b)`; a compiled program's runtime options
  go between `+RTS` and `-RTS` (or in `BENDRTS`), so `--threads`, `--gpu`
  and a plain `--` reach `IO.args` and `--RTS` ends option reading;
  `TCP.send`'s unsent residue is a `List<&2, U32>`; `F32.round` rounds once
  (0.49999997 now rounds to 0, which changed ezaudio's MP3 bytes on that
  edge, and every check still passed: a Base change that alters what a
  package outputs is the maintainer's call, so stop and ask, even when the
  new behaviour looks more correct); a Nat crosses to JS as a number, not a BigInt; `--publish` mines a
  proof of work (below). From 2.0.38 to 2.0.40: Base
  declares `type Tool` (`Tool.Mouse`, `Tool.Finger`, `Tool.Pen`) and Event
  gains `Press`, `Leave`, `Lost` and `Focus`, so a user `type Tool` or a
  constructor of one of those names is a duplicate declaration (ezhttp's
  internal `Step.Lost` became `Dropped`, ezmcp's public `Tool` became
  `ToolSpec`, ez's `Tool` became `Cli`); `--publish` sends the `README.md`
  beside the entry, inside the hash (over 64 KB refused), so ez < 1.14
  computes a different hash for any package with one; 2.0.39's
  `--publish` refuses files outside the entry's directory. Survey first: fetch each repo's deps and run its
  entry and every PROOF.bend on the new bend (`references/porting.md`).
  bend stops at the first error in a file, so a survey line is a lower
  bound: ezjson showed one broken proof and had five. A proof that fails
  only because it imports an effect is fixed by moving the effect into a
  sibling module no law file imports, not by exempting it.
- **Never use the `bend`, `ez` or `bolt` on PATH.** A machine-wide install
  drifts from the fleet (one sat at bend 2.0.28 while the fleet was on
  2.0.40 and failed every `bend PROOF.bend`), and an agent's shell runs no
  direnv hook. Run tools from the repo's flake (`nix develop -c bend …`) or
  by store path from `nix build`.
- **ez carries its own bend.** The ez binary's wrapper puts the bend ez was
  built with first on PATH, so `ez test` and `ez prove` from an ez built on
  the old bend run the old bend, whatever is on your PATH. Until ez
  releases on the target, gate with bend directly, or build ez from a
  branch that pins the target.
- **When ez's own gate can't read the new bend**, the interim package flake
  runs the proofs itself: bend at the new rev, the `ez` input pinned to ez's
  own bend rev instead of following, and `checks.proofs` a `runCommand`
  that runs bend on every PROOF.bend with
  `BEND_LIB = ez.bendLib ./ez.lock.toml` and requires the first line
  `ALL PROOFS CHECK` (`references/flake.md`). ez.mkProofs comes back in the
  tooling pass, once ez releases on the new bend.
- Check branch protection is uniform. Each package repo should carry the same
  ruleset: PR required, `check / check` required, no force-push or deletion,
  squash only, auto-merge on, delete branch on merge. Fix drift with
  `gh api repos/<org>/<repo>/rulesets`. See `references/github.md`.
- **Hub names.** Keep `publish-as`/`version` out of `ez.toml`: release-please
  would have to bump `version`, and the name is a publishing decision, not
  package content. Name each release when publishing instead (step 3.6).
  bend accepts any `[a-z][a-z0-9-]{0,63}`, and the hub decides: 12 to 64
  characters register free on first publish, 3 to 11 are auctioned (Bender
  credits, bid at `hub.bend-lang.com/n/<name>`), shorter ones are refused.
  The Emerging-Patterns fleet owns `bolt`, `snap`, `shake`, `ezx` (ez's
  library; `ez` is too short), `ezhttp`, `ezjson`, `ezsys` and `ezmcp`; the
  rest publish as `emerging-<repo>`. ezhttp and ezjson published as
  `emerging-ezhttp`/`emerging-ezjson` through 0.22.0/1.4.0; those releases
  stay on the hub under the old names.
  Before publishing, ask the hub, read-only, with the `bend login` key
  (`~/.bend/bender.json`) as a bearer token:
  `GET https://hub.bend-lang.com/publish-check?name=N&version=X.Y.Z.0` must
  answer `"name":"yours"` or `"free"` and `"version_ok":true`. A version only
  goes up, so name the newest release, not old ones after it.
- **Layout, LICENSE and description** (checked before any publish, which is
  permanent). The hub shows the first line of the first walked file by path
  (LICENSE aside) as the description, and bend adds a LICENSE only from a
  directory that holds a walked file. ez init's layout gets both right:
  `main.bend` at the package root, opening with `# <name>: <one sentence>`,
  the LICENSE beside it, and every other module under `src/` (so nothing but
  LICENSE sorts before `main.bend`). A flat layout (`b64.bend` before
  `main.bend`) shows the wrong module's header; an entry in a subdirectory
  (`ezaudio/main.bend`, `ledger/manifest.bend`) walks no LICENSE and is
  published as MIT-0, the hub terms' default, for good. Move such a package
  to ez init's layout (`feat!`: module paths change) before its next publish.
  The hub's `GET /packages.json` lists `desc` and `license.id` per package.

## 1. What "latest" means

The newest **GitHub release tag**, not the default branch head. If a repo has
feat/fix commits since its last tag, release it first. Merge its open
release-please PR (step 3), then use the new tag. Other sessions may be
merging while you run. Take each release as it stands when you merge it, and
note what landed after.

## 2. Order

Release in `fleet_graph.py` order: a package only after every package its
`[deps]` name is released and published. Tools and flake inputs are not edges.
bolt, for example, needs shake, ezjson and snap, not ez, so it releases
before ez and ez's `[tools.bolt]` can then point at the new bolt.

## 3. Release one package

For each package in order:

1. **Bump deps** on a branch, **by hub name**: fleet packages depend on
   each other through versioned hub imports, `import <name>@X.Y.Z.0/<path>`,
   not git pins and `import 0x…/` (those predate bend's named imports).
   `BEND_LIB=$PWD/.ez/lib $EZ add <name>@X.Y.Z.0` records
   `hub = "<name>@X.Y.Z.0"` with the hash the hub answers; a git-pinned dep
   of the same name has to go first (`$EZ remove <dep>`). Then rewrite
   **every** import of the old version in tracked `.bend` files (LAWS,
   PROOF, bench and tests too, not only the entry's walk) to the new name
   **and the new path**. Layouts move between releases, e.g. `value.bend`
   became `src/value.bend`. Then run `$EZ lock`, which refuses an import
   that ez.toml doesn't name, which is how you find the stragglers. Only a
   dependency with no hub name (a third-party package published by hash,
   e.g. noah-emp/bend-sha256) stays a git pin. The hub can time out a TLS
   handshake for a minute at a time: `ez add` then writes nothing, so retry.
2. **Breaking changes**: read the dependency's CHANGELOG. Port the dependent to
   the dependency's **public interface** only (its `main.bend`). A dependent
   must not import or prove a dependency's internals (`src/…`). It takes what
   the dependency proves as trusted: cite the dependency's law files (e.g.
   `eztoml's laws/GetFindsFirstPair.bend`) in the prose of the dependent's
   guarantees that rest on them, and state the dependent's laws over its own
   code. If a dependent needs a property the dependency doesn't prove, the
   fix is a new proved guarantee upstream, not a private proof downstream. Large
   ports suit one subagent per repo (see `references/porting.md`).
   Read the changelog for **semantic** changes too, not just the ones that
   stop compilation. snap 1.0.0 began returning stdout and stderr
   interleaved in the order they were written. Nothing failed to check, but
   every caller that parsed combined output by position had to be audited.
   If the dependent's own users will see a change, say so in a
   `BREAKING CHANGE:` footer so it lands in the release notes.
   A guarantee whose prose says it is only partly proved is weaker than a
   proved one. Adopting that release means the dependent's laws rest on an
   unproved claim. That's the maintainer's call. Say so where the dependent
   cites it, so the weakness stays visible.
3. **Gate** with the current ez and bend: `bend <entry> --check-only`, every
   `PROOF.bend` prints `ALL PROOFS CHECK` (`$EZ prove`), `$EZ test`, and `nix flake check` if
   you can. LAWS files listing TODOs are normal (the proof discharges them).
4. **Commit** with a conventional type release-please will release: `fix(deps):`
   or `feat(deps):`, or `!` for a breaking change. Repos here use
   `versioning: always-bump-minor`, so breaking changes bump the minor, never
   the major. Push, open a PR, and `gh pr merge --squash --auto`.
   A squash commit's subject is the **PR title**: a PR titled `build: …`
   whose branch also holds `fix:` commits releases nothing. Title the PR
   with the type that should release (`fix(lint): …`), or pass `--subject`.
   If one already merged, add `BEGIN_COMMIT_OVERRIDE` (step 5) to its body.
   When the commit carries a `BREAKING CHANGE:` footer, merge with the
   commit's own message (`gh pr merge N --squash --subject "<subject> (#N)"
   --body "<the commit body>"`): a squash otherwise takes the PR body, and
   release-please only sees the footer if it survives the squash.
   **Merging under auto mode.** The classifier blocks merging a PR you
   opened yourself without review, and merging one with no checks (the
   actions and skills repos have no CI). Before a long run, ask the user
   for a standing "merge when green" and say which PRs it covers; workflow
   PRs may still need their explicit OK.
5. **Release**: release-please opens `chore(<branch>): release X.Y.Z` as
   `github-actions`. CI does **not** run on PRs a bot token opens, so the
   required check never reports. Close and reopen the PR as yourself
   (`gh pr close N && gh pr reopen N`), enable auto-merge, and wait for the tag
   and GitHub release.
   If release-please rewrites the PR after you reopen it (another merge
   landed), the check again never reports: reopen it once more.
   **No release PR at all** after a `fix:` merge means release-please could
   not parse the squash commit: its log says `commit could not be parsed`.
   A body line such as `io_eff(CID(Name), run, need)` reads as a footer. Add
   `BEGIN_COMMIT_OVERRIDE` / `fix: …` / `END_COMMIT_OVERRIDE` to the merged
   PR's body and re-run the release-please workflow run.
6. **Publish** the tag. Normally nothing to do: each repo's
   `release-please.yml` has a `publish` job (shared `publish.yml`) that runs
   when release-please cuts a release and publishes the tag as
   `<hub-name>@X.Y.Z.0` with the `BEND_HUB_KEY` repo secret. It builds ez
   from the repo's flake (`packages.ez`, else the locked `ez` input), gates
   on the flake's own `checks.<system>.proofs` (on the flake's bend, so the
   interim flake works; `ez prove` only when there is no such check),
   refuses a missing LICENSE, a `manifest/` entry or a name the hub won't
   take, then uploads and checks the name resolves (actions 73b2fbc). Check
   the run; if it failed, fix the cause and retry with the repo's
   `publish.yml` (workflow_dispatch: `tag`, `dry-run`). Run it with
   `dry-run` first when anything about the flow changed. See
   `references/github.md`.
   The release job reads the workflow at the release commit: a pin or
   caller fix must land **before** the release PR merges, or that release
   publishes with the old one. The dispatch retry reads the default
   branch's `publish.yml` and checks out the tag, so it is the fix for a
   tag cut under an old pin: move the pin on main, then dispatch
   (shake 0.6.0, snap 1.3.0, ezhttp 0.10.0 and ezjson 1.2.0 went that way).
   `scripts/publish_hash.sh` is the last resort, for a tag whose own flake
   can't gate.
   A version the hub already holds can't be named again: bolt 1.16.0's
   retry found `bolt` at 1.17.0, cut meanwhile with the same package, so
   1.16.0 stays off the hub. That is fine; say so.
   Publishing is public and permanent, but content-addressed, so re-publishing
   the same tag returns the same hash. A hub name's version only goes up, so
   when a tag has a defect (old description, missing LICENSE) skip it and
   publish the next release rather than naming a bad one.
   **`manifest` is reserved at a package's root.** The hub serves each
   package's own manifest at `<hash>/manifest`, and it refuses a package
   with a top-level `manifest/` directory. Rename the directory.
   **Only a real release goes to the real hub.** Every other `--publish`
   (a repro, an experiment, a script under test) runs with `BEND_HUB` set to
   a local stand-in, and you check it is set before running it: bend uploads
   to `https://hub.bend-lang.com` whenever `BEND_HUB` is unset, and a test
   upload there is public and permanent (an agent's 2026-09-25 `manifest/`
   repro is still on the hub as `0xb3a098ff…`). The stand-in is ez's
   `src/check/oracle.bend`, which accepts an upload, computes the package
   hash the way bend does, and serves the files back:

   ```bash
   mkdir -p "$TMP/hub"
   bend <ez>/src/check/oracle.bend "$TMP/hub" 8765 &   # GET / answers ok once it is up
   until curl -fs http://127.0.0.1:8765/ >/dev/null; do sleep 1; done
   BEND_HUB=http://127.0.0.1:8765 bend main.bend --publish
   ```

   Since 2.0.37 `--publish` first reads the difficulty from the hub's
   `GET /pow.json` and posts `{"files": .., "nonce": N}`; the oracle answers
   `{"pow": 1}` (ez #144), so an older oracle fails every upload with
   `pow.json answered: 404`.
   It takes uploads by hash only. For name questions use the real hub's
   read-only `GET /publish-check` (step 0), never a trial named publish.
   ez's own tests already run this way (`tests/publish.bend`,
   `tests/publishing.bend`). A refused upload (a check that fails before any
   bytes are sent) is also safe to reproduce against the real hub.
7. A hash that did not change is fine when the entry's walk didn't change,
   e.g. ezhttp's `json.bend` is only reached from LAWS, so bumping ezjson left
   ezhttp's hub package identical. Say so rather than assume a mistake.

A third-party dependency (e.g. Giulio2002/bend-sha256) is not yours to
publish. Pin the entry whose walk its author published, so the hash matches
the one in their README (`package.bend` → `0xda83…`), rather than a smaller
walk nobody put on the hub. When upstream lags a bend release, fork it, open
the fix upstream, pin the fork's rev, and publish the fork by hash only with
the maintainer's (your user's) say-so: a package whose walk reaches it
cannot be fetched by a plain bend user until it is on the hub. With no
LICENSE it goes up as MIT-0.

## 4. Tooling pass (after ez and bolt are released)

In every repo, one PR:

- `flake.nix` inputs are `nixpkgs`, `bend` and `ez` only, with
  `ez.inputs.{nixpkgs,bend}.follows`. **No `bolt` input.** bolt comes from the
  lock's `[tools.bolt]` through ez's nix lib: `ez.mkLint { src = self; … }`
  for the lint check, `ez.toolPackage { name = "bolt"; src = self; inherit bend; }`
  or `ez.devPackages self` for the package or shell. Removing the bolt input
  also removes the duplicate `ez_2` lock node. Runtime flags for a tool
  wrapper go through `ez.rtsFlags bend [ "--gpu" "off" ]`, which writes
  `+RTS … -RTS` on bend 2.0.38 and later.
- Every `Emerging-Patterns/actions` workflow the repo calls (`ci.yml`,
  `tag.yml`, `publish.yml`, `release-please.yml`, ez's `lock-upgrade.yml`)
  pinned by the same commit SHA, never `@main`.
- Pushing a change to `.github/workflows/` over HTTPS needs a token with
  the `workflow` scope; without it GitHub refuses the push even for an org
  admin. Add it once with `gh auth refresh -h github.com -s workflow` (a
  device-code login the user approves) rather than borrowing another
  account's token, which may have no access to a new repo (noah-emp got a
  403 on ezmcp and ezsys).
- `[tools.bolt]` at bolt's new release, by its hub name:
  `hub = "bolt@X.Y.Z.0"` and nothing else in the table. Edit the version,
  then run `$EZ lock`, which records the package's hash and the files of
  everything it imports in `ez.lock.toml`, so bolt builds with git asked
  nothing. `$EZ lock --upgrade` does not move a hub pin, and `ez tool` refuses
  one edited since the lock was made. An ez older than 1.36.0 cannot read such
  a pin: move the flake's `ez` input to 1.36.0 or later in the same PR. Wait
  for bolt's publish job, not only its tag. bolt itself has no pin, because it
  lints itself with the bolt it builds.
- Run the bolt you pinned. A dev shell or a PATH left from before the bump
  still has the old one, and an old formatter undoes what the new linter
  asks for: compare `bolt --version` with the pin first.
- Drop `extraFlags` from `mkProofs`. Current ez's `ez test` takes no flags
  (`ez prove` is the proof gate), and the old `--unit-only` was silently
  ignored.
- `nix flake update ez bend`, then `nix flake check`, then PR with auto-merge.
  Use `chore:` or `build:`, since this doesn't change package content and
  needs no release. `references/flake.md` has the template.
- **A new bolt finds new lint: fix it.** Rules added since the old pin
  fire on code that passed before. Fix every finding `bolt check` reports,
  warnings included, in the same run, so each repo checks clean. Don't lower
  a rule to `warn` to get green and don't file "lint debt" issues: a parked
  level is debt nobody pays. Breaking a package's public API to fix a
  finding is fine; it ships as `feat(lint)!:` with a `BREAKING CHANGE:`
  footer. Coverage (L001) means a law reaches the def: move pure code out of
  modules that run effects and give it a law, delete dead code, and mark
  only true IO drivers `# noqa: L001 <reason>`. A closed law (L002) is
  quantified or, when a general law already implies it, deleted; a fixture
  check that is neither moves to a test the flake runs, never just away.
  A finding whose own advice is wrong (a generated data table under S010)
  is a bolt bug: fix the rule in bolt and re-pin, rather than noqa it.
  Large repos suit one subagent per repo; give each the bend to use
  explicitly (see §0: the `bend` on PATH may not be the fleet's).
- **bolt 1.26 regrouped the rules.** `unsafe` (and `table`, `hoist`,
  `ring`, `unit`, `scan`) are retired: a bolt.bend that still sets one gets
  C011, so delete the def. `coverage` (L001) and `closed` are off unless
  bolt.bend names them, so a repo that relied on the `laws` group silently
  loses its coverage gate (and its old `# noqa: L001` comments turn into
  S005 "silences nothing" errors): add `def coverage() -> String: "error"`,
  not a demoted S005. bolt 1.27's coverage is stricter than 1.22's; fix
  what it newly finds, as above.
- **bolt 1.65 lints with `bolt check`.** Bare `bolt`, `bolt lint` and
  `bolt <file>` no longer lint, so `[tools.bolt]` ≥ v1.65.0 needs ez ≥ 1.16.0
  in the flake (its mkLint runs `bolt check` for such a pin): move both in
  the same PR.
- **`trace` is gone.** On the first bolt release with bolt#257, delete
  `def trace()` from `bolt.bend`: `trace` (L005) was removed, and the
  setting is now an unknown-setting finding (C011). A repo that still keeps
  SPEC.md is then checked against it by nothing; moving it to law files is
  its own PR (bend-spec's spec-first-feature, `references/adopting.md`).

## 5. READMEs (a plain Bend user)

For each package, in the tooling PR or a `docs:` PR. Since bend 2.0.40 the
`README.md` beside the entry is part of the package and its hash, so a README
edit reaches the hub only with the next release; a `docs:` commit doesn't cut
one, so the hub keeps the old README until something else releases:

- **Install** leads with plain Bend and the hub name:
  `import <name>@X.Y.Z.0/main.bend as X`, which bend resolves at the hub and
  fetches on first run. ez (`ez add <org>/<repo>`) comes second.
- **release-please writes the package's own version**, not you. `README.md`
  is in `extra-files` in `.github/release-please-config.json` (type
  `generic`), and every place that names `<name>@X.Y.Z.0` is in a block:

  ````
  <!-- x-release-please-start-version -->
  ```
  import <name>@X.Y.Z.0/main.bend as X
  ```
  <!-- x-release-please-end -->
  ````

  In a block it rewrites the first `N.N.N` of every line, whatever it is: a
  line names the version once, and an address (`127.0.0.1`) or a dependency's
  version stays outside. An example that holds one lists the package's own
  imports first and closes the block with a `# x-release-please-end` comment
  after them, inside the fence. The config also sets `"always-update": true`:
  without it an open release PR is left alone until its notes change, so a
  README line tracked since then is released naming the old version.
- Don't write the package's hash. The README is part of what is hashed, so no
  README can state its own. Link to `https://hub.bend-lang.com/name/<name>@X.Y.Z.0`,
  which answers with it, for pinning by content.
- State the bend the package needs (2.0.32+ for anything reading argv or
  the new verdict). For the one it is built and checked on, point at
  `flake.nix`: nothing updates a number written here.
- A **dependency's** version in an example is not tracked: move it by hand
  when you bump that dependency.
- A **tool** whose entry is its program (bolt; ez as `ezx` since 1.4.0) is
  built from the hub with nothing but bend: a file holding
  `import <name>@<ver>/main.bend as T` and `def main() -> IO(Unit): T.main()`,
  then `bend t.bend -o <tool>`. Lead with that, then the clone/nix build.
- Every import names the current release with paths valid at that tag. A
  snippet that names a type imports the module that defines it
  (`…/src/value.bend` for ezjson's `Json`).
- Run `scripts/readme_versions_check.py . <name>` and
  `scripts/readme_hub_check.sh README.md <hash>` until both exit 0. Note
  a fetch from the hub can time out: retry before debugging. On an open
  release PR the second one fails, since its version isn't on the hub yet.

## 6. Finish

Re-run `fleet_graph.py`. Every dep is at the latest tag with `hub=ok`, no
`publish-as` anywhere, and flake pins are current. Report one table: repo,
release, hash, hub, README check, flake ez rev. Also list what you could not
finish and anything upstream you found (missing proved guarantees, packages
whose entry doesn't reach a module the README advertises).

Look for issues users filed against the bend you moved to
(`gh issue list -R <org>/<repo> --search <version>` in every repo). For
each one the run fixed: import the released package from the hub with only
the target bend and confirm the report's failure is gone, then comment
with the fixing PRs and the hub name and hash, and close it. Releases on
the hub are permanent, so say which older versions stay broken.

`ez test` is not in CI. Run it on ez with `bin/ez.bin` built from the tree:
its suites start servers from `src/check/` and can rot unseen (they did,
from ez 1.4.0's move of `check/` until 1.7.0).

## One package

Do step 0 for that repo, then step 3 for it alone. If its own deps are stale,
release them first, recursively, in graph order. Then steps 5 and 4 for it.
Finally list its **dependents** (`fleet_graph.py` shows who pins it) and
either bump them too or report them as stale. A release nobody pins is only
half an upgrade.
