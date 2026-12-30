# Specify: the decisions, guarantees, and law files

Guarantees live directly in `laws/<Name>.bend` (prose on top, quantified
laws below) and trusted assumptions live in `# Trusted, not proved:`
comments on the code. Do not commit `docs/rfc/` or `SPEC.md` files into
the repository; keep rationale and decision history in the conversation
and PR descriptions.

## Contents

- The decision list
- Writing guarantees
- What is trusted
- Decided behavior changes
- The law files
- Asking the linter for changes

## The decision list

Once the audit is ready, give the maintainer the open questions as a list
they can answer in one reply. For each item:

- what the code does now, with the evidence (audit finding, confirmed run);
- the options, briefly;
- your recommendation and why, citing an established tool where the
  choice is a convention (ez took cargo's dependency naming: the package's
  own name first, `--rename` to override);
- whether it is a behavior change, and what it breaks.

Maintainers approve such lists in bulk ("accept every recommendation"),
which is efficient and only safe because each item carried its evidence.

Decide per case which accidents become guarantees. A behavior users will
rely on and that a refactor could silently break becomes a guarantee
(refusing to overwrite a ledger, how a dependency is named); a behavior
that was simply wrong and that nobody should rely on either way is fixed
without adding a permanent interface guarantee.

## Writing guarantees

spec-first-feature step 2 has the wording rules. What is different at
audit scale:

- **Group by area with a shared name prefix** (bolt's `Cli`, `Config`,
  `Lsp`, `Output`; the rule guarantees as `<Slug>Reports<What>`). The file
  name is the guarantee's identity.
- **Write each guarantee from the verdict, not the README.** Where the
  verdict was partly or fails, the prose states the decided behavior and
  notes what stays partly proved until the behavior change lands.
- **Choose one headline guarantee.** It is the one whose failure would
  make the tool pointless (ez: the lock is reproducible from committed
  inputs). Its law is usually a frame property, and stating it forces you
  to define exactly what the command may read.
- **Contractual versus incidental output.** Guarantees talk about exit
  statuses, bytes of written files, and plans; never about message wording.
  Planners return structured outcomes that a renderer turns into text, so
  rewording touches no law.
- **For a linter, one guarantee per rule**, worded from the header: "`nat`
  reports exactly one finding for each token the lexer reads as a Nat
  literal of 1000 or more, and none for any other token." Add cross-rule
  guarantees where they matter (bolt's `ExemptPathsYieldNoFindings`,
  `CodeRulesIgnoreCommentsAndStrings`).
- **A property that spans releases cannot be a law,** since a law sees one
  version. Split it: bolt's "codes are stable" became
  `OutputCodesMapOneToOne` (slug to code is one-to-one, proved) and a
  comment on `src/codes.bend` that a released code is never renumbered,
  which review keeps.

## What is trusted

What the gate cannot check gets no law and no file. Each assumption goes
one of three ways:

- one that holds for every Bend project is not written down: the Bend
  checker is sound, the proof-gate runner reads the first line correctly;
- one that rests on a pinned dependency is a citation of that dependency's
  law file in the prose of the guarantee that uses it
  (`eztoml's laws/GetFindsFirstPair.bend`);
- one specific to this project is a comment on the code that assumes it,
  in that module's header: `# Trusted, not proved: ...`. The usual ones:
  each interpreter reads the World and executes plans faithfully; each
  other program's answers (git's refs, nix's hash, the publisher's hash);
  foreign code, such as bolt's directory walk in `src/walk/disk.bend`.

A repository setting the gate relies on (branch protection) has no code to
sit on, so `AGENTS.md` states it.

Narrow a trusted assumption whenever the project can check the answer
itself. ez checks every hub body against its hash, so "the hub serves what
was published" reduced to availability. Every one is a place the gate
stops looking, so the PR that adds one must justify it.

## Decided behavior changes

Each decided behavior change lands as its own PR, separate from the
rollout phases, and its PR description lists the change and how it was
checked against master's binary. A guarantee that depends on a change
stays partly proved until the change lands.

## The law files

`laws/` is the single list of guarantees, in the layout bolt and eztoml
use (spec-first-feature's SKILL.md and `references/adopting.md`):

- `LAWS.bend` and `PROOF.bend` at the package root hold only imports, one
  pair per repo;
- each guarantee is `laws/<Name>.bend`, its prose on top and its
  quantified laws under it, proved by `proofs/<Name>.bend`;
- a guarantee proved only in part says in its prose what is proved and
  what is missing;
- shared definitions go in `laws/defs/`, shared lemmas in `proofs/lemmas/`;
- the root `LAWS.bend` header says what the laws cover and the gate.

Land the law files in the first rollout phase, moving any existing laws
that already prove a guarantee into its file. Update law file prose in the
same PR whenever a decision changes.

## Asking the linter for changes

When bolt's rules do not fit the spec, change bolt, not the spec. ez asked
for an opt-in strict closed-law rule (bolt v0.9.0's `quantify`), and the
move to one law file per guarantee needed bolt to find law and proof files
by following imports (bolt#257, which also removed `trace`). File an issue
or a PR in bolt with the concrete case, pin the bolt commit that has the
change, and re-pin to the release tag when it ships.
