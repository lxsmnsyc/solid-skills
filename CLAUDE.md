# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

A Claude Code plugin (`solid-skills`, marketplace `lxsmnsyc-solid-skills`) made of Agent Skills for SolidJS 2.0. There is no build step and no package manager. Each skill is Markdown instructions plus optional Python 3 scripts that use only the standard library.

## Commands

```
python3 -m unittest discover tests                    # all tests
python3 -m unittest tests.test_<skill>                # one file
```

Run the test file for the skill you changed, not the whole suite.

Never run `claude plugin eval`. It costs tokens.

## Layout

- `skills/<name>/SKILL.md`: the skill. Its frontmatter `description` decides when it triggers, so it lists trigger phrases ("Use this skill whenever ...").
- `skills/<name>/references/`: files the skill loads on demand, to keep `SKILL.md` short.
- `skills/<name>/scripts/`: helper scripts the skill tells the agent to run.
- `skills/<name>/evals/<case>/`: eval cases. Cases about private repos are named `private-*` and are gitignored, as are `evals/results/`.
- `tests/test_<skill>.py`: unittest tests for each skill's scripts.
- `.claude-plugin/plugin.json`: plugin manifest and version.

## Accuracy

Skills teach Solid 2.0. 1.x content lives only in the `migration` skill. That covers 1.x API names, "was X, now Y" maps and upgrade steps. No other skill has 1.x APIs or "was X, now Y" notes. Check every API name, signature and behavior against the Solid 2.0 source or docs before writing it into a skill. Code examples must run on the Solid 2.0 version the skill names.

`PLAN.md` lists the planned skills and the rules each one holds. Update it when a skill ships or a rule changes.

## Adding or changing a skill

Every addition or fix does all of these in one commit:

1. Bump `version` in `.claude-plugin/plugin.json` (minor for a new feature or skill, patch for a fix).
2. A new skill also goes into the README's skill list and gets a README section of its own. Update the `description` in `plugin.json` and `marketplace.json` when the summary changes.
3. Add or update `tests/test_<skill>.py` for any script change.

Prose in skills, README, commits and PRs follows the plain-writing skill from `lxsmnsyc/agent-skills`: short sentences, no em-dashes, no stock phrases or metaphors.

Commits use Conventional Commits scoped by skill, such as `feat(signals): ...`, with a body that says what changed and ends with the version bump.
