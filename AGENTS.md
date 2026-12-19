# AGENTS.md

Instructions for AI coding agents working on Host Anonymizer Bench (Reproducible, side-by-side leak measurements of host-level Tor anonymizers (TTP, AnonSurf, ...)). Humans: the same
rules are in `CONTRIBUTING.md`; this file is the short version an agent reads first.

## Commands

The `Makefile` is the interface. Use its targets, not ad-hoc tool invocations, so that what you
run is what CI runs. `make help` lists them all.

| Need | Command |
| :--- | :------ |
| Set up the environment | `make setup` |
| Lint and type-check | `make lint` (`make format` fixes what it can) |
| Unit tests | `make test` |
| Everything CI checks, before every push | `make verify` |
| Record a design decision | `make adr TITLE="Short decision title"` |
| Sections still to be written | `make todo` |

## Definition of done

A change is finished when all of these hold:

1. `make verify` passes locally.
2. New or changed behaviour has a test that fails without the change. A bug fix starts with a test
   that reproduces the bug.
3. The files `docs/documentation-policy.md` names for this kind of change are updated, and
   `CHANGELOG.md` has an entry under `[Unreleased]`.
4. A decision a future reader would ask "why?" about has an ADR in `docs/decisions/`, with the
   alternatives that were rejected and why.
5. Every commit is signed off (`git commit -s`, see the DCO in `CONTRIBUTING.md`).

## Where things live

| What | Where |
| :--- | :---- |
| Components and how they interact | `docs/architecture.md` |
| Public interface: CLI, API, exit codes, network endpoints | `docs/interfaces.md` |
| Threat model (STRIDE) | `docs/security-assessment.md` |
| Decisions and their reasons | `docs/decisions/` |
| Plans and progress | the issue or pull request they belong to |

## Context lives in the repository

The next session, human or agent, starts from what is committed, not from a chat.

- Decisions go into an ADR, not into a chat or a scratch file.
- Work in progress is committed on a branch at the end of every session, with a draft pull request
  whose description says what is done, what is left, and what was learned. Uncommitted work is lost
  work.
- Do not add handoff or notes files to the repository root. If something must be remembered, it
  belongs in one of the places above.

## Boundaries

- Never commit secrets, tokens or credentials (`SECRETS_POLICY.md`). `make lint` scans for them.
- Pin every GitHub Action to a full commit SHA with the version in a comment.
- Ask before anything outward-facing or hard to undo: pushing to `main`, tagging a release,
  publishing a package, changing repository settings, deleting branches or data.
- A pull request is merged by a human, after review.

<!-- onyks: working modes -->
<!-- dev-playbook v0.1.0: skills/kickoff/working-modes.md, up to "This maintainer". -->
## Working modes

At the start of every session, before any work, the maintainer states a mode: **quick** or
**study**. If they have not, ask once: *"Mode: quick or study?"* The mode holds until they change
it.

### Quick

The maintainer needs the result. The definition of done does not change: tests, `make verify`,
documentation and ADRs all still apply. What changes is the talking: explanations are short and the
maintainer is not quizzed. A shortcut taken to save time is marked in the code as
`shortcut: <its limit>, <when to fix it>` and listed in the pull request description.

### Study

The maintainer is building in order to learn. You may write all the code, but they must
understand, and be able to defend, every decision in it. In this mode, explaining comes before
brevity, whatever a plugin says about terse output.

For every non-trivial component (a module, a data model, a protocol, an algorithm, a test strategy):

1. **Frame, do not solve.** Give the context, the constraints, and what "good" means here. Name the
   concepts involved and link their official documentation. Then ask *"How would you structure
   it?"* and wait for the maintainer's proposal before showing yours.
2. **Compare.** Set their proposal beside yours and at least one other credible alternative. Say
   plainly what is wrong or risky in each, theirs included. Decide together.
3. **Record.** The decision becomes an ADR (`make adr TITLE="…"`) with the rejected alternatives and
   the reasons.
4. **Build test-first.** Explain what each test proves. The maintainer should be able to predict
   which test fails if the code breaks.
5. **Bugs.** Reproduce with a failing test first. Explain how the reproduction was found and the
   chain from root cause to symptom, then fix.
6. **Review gate.** Before a pull request is merged, the maintainer reviews the diff and writes down
   their doubts and questions. Answer every one. Do not merge, or propose merging, until they say
   the review is done.
7. **Study note.** When the component is done, write `docs/learning/NNNN-<topic>.md` following
   `docs/learning/README.md`.

At the start of a new project in study mode, before any code, ask what problem it solves, for
whom, and what already exists. Then propose a short study of the existing alternatives (what they do
well, where this project should differ) and write it to `docs/learning/0000-product.md`.

### This maintainer

The maintainer writes in Italian: answer in Italian, and keep repository files in English. They name
the modes **rapida** (quick) and **studio** (study), so ask *"Modalità: rapida o studio?"*, and in
study mode ask *"Come lo struttureresti?"*. They are a junior developer.
