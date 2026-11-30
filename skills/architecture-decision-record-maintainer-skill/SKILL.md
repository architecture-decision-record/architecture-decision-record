---
name: architecture-decision-record-maintainer-skill
description: Use when working ON the joelparkerhenderson/architecture-decision-record repository itself - adding or editing a decision-record template, example, or document in locales/en-001; translating a locale; changing the SvelteKit website; updating counts, llms.txt, or these skills; running the locale audit and site checks; committing, pushing, and publishing the site subtree; or reviewing a contributor's PR. Not for writing an ADR in some other project - use architecture-decision-record-skill for that.
---

# architecture-decision-record maintainer skill

This repo is a content-and-translation project: ADR templates, examples, and
documents (English source in `locales/en-001`, translated into many locales),
a SvelteKit website, and two Claude Code skills. It is spec-driven.

## Read first (canonical guidance)

1. `AGENTS.md` (root): map, rules, pre-commit checklist. `CLAUDE.md` is not used here; `AGENTS.md` is canonical.
2. `spec/README.md` is the **single source of truth**: `repository.md` (layout, counts, verification, delivery), `content.md`, `locales.md`, `website.md`, `agents.md`, and `locale-specific-search-picker/`. If a README, skill, `llms.txt`, or the site disagrees with the spec, fix that file (or change the spec deliberately first).
3. `AGENTS/*.md`: step-by-step task guides, indexed by `AGENTS/README.md`: `translate-locale`, `add-template`, `add-example`, `update-website`, `publish`, `review`.
4. `architecture-decision-record.github.io/AGENTS.md`: website working rules.
5. `CONTRIBUTING.md`: the contributor-facing version of the check commands.

Do not hard-code counts (documents, templates, examples, locales) from memory or
from this file: they change, and the spec and `static/llms.json` are where they
are recorded. Run `ls locales/en-001/{documents,templates,examples}` for the truth.

## Layout

```
README.md                        English overview (also parsed to build the site guide)
spec/  AGENTS/  AGENTS.md        specification, task guides, agent rules
skills/                          the two skills (user + this one); user skill has reference/{templates,writing-guide}.md
locales/index.md                 locale index (locales/README.md is a symlink to it)
locales/en-001/                  source-of-truth English: documents/, templates/, examples/, root index.md
locales/<lang>-<region>/         translations; section and page directory names are translated too
scripts/audit-locales.py         locale audit (must exit 0)
scripts/build-locale-sitemaps.py, tools/gen_sitemap.py   sitemap generation
docs/audits/                     recorded audit write-ups
architecture-decision-record.github.io/   SvelteKit site, published via git subtree
```

## Hard rules (from AGENTS.md / spec)

- Edit English in `locales/en-001` first, then translate; never the reverse.
- In every content directory `README.md` is a **symlink to `index.md`** (`ln -s index.md README.md`). Edit `index.md` only. Symlinks of that kind are the only ones allowed.
- Never hand-edit `.locale-peer-id` files; a new page gets one fresh 32-hex id in `en-001`, copied to every locale.
- Never translate `LICENSE.md` files; keep product names, code, and URLs untranslated.
- Never hand-edit generated files: `architecture-decision-record.github.io/src/content/`, `src/lib/locale-pages.json`, `static/llms.txt`, `static/llms.json`, `static/search/*`, sitemaps. Regenerate with `pnpm run content`.
- Translate locales one at a time, serially, not with parallel subagents.
- When counts change (templates, examples, locales), update the spec, regenerate llms files, and update both skills together.
- Keep `AGENTS.md` under 40,000 bytes; put detail in `spec/`.

## Common tasks

- **Add a template**: follow `AGENTS/add-template.md`. Create `locales/en-001/templates/decision-record-template-<by|for|of|using>-<name>/index.md` (+ `README.md` symlink, `LICENSE.md` if the source carries one, fresh `.locale-peer-id`); add it to the `Templates:` list and the "ADR example templates" section of `README.md` and to the templates section index; then translate to all locales; update spec counts and `reference/templates.md` in the user skill.
- **Add an example**: `AGENTS/add-example.md`; new directory under `locales/en-001/examples/<slug>/`, link it from the examples index, translate.
- **Add a tool or guardrail link**: edit the relevant `README.md` section (guardrails: paragraph under "Decision guardrails for pull requests" plus a bullet under `Tools:` in "For more information"; general tools: only the `Tools:` bullet). Terse, factual, vendor-neutral, license noted if open source. The README sections are wrapped in `<div class="include" data-path="locales/en-001/documents/...">`; keep the wrapped content and the matching `locales/en-001/documents/<slug>/index.md` consistent.
- **Translate a locale**: `AGENTS/translate-locale.md`: build the slug map, translate documents, templates, examples, section indexes, root `index.md`; copy peer ids; register in `locales/index.md` and `LOCALES` in `src/lib/locales.js`; run the audit and `pnpm run content`.
- **Website changes**: `AGENTS/update-website.md` and `spec/website.md`.

## Build, test, check

```sh
python3 scripts/audit-locales.py        # locale audit; must exit 0
cd architecture-decision-record.github.io
pnpm install
pnpm run content                        # regenerate; must leave no uncommitted changes
pnpm test                               # node --test tests/*.test.mjs (language router)
pnpm run check                          # svelte-kit sync + svelte-check
pnpm run build                          # generate llms/sitemap, vite build, locale sitemaps
pnpm run verify                         # crawl built site: 0 broken links/anchors
pnpm run a11y                           # axe-core on key pages and 45 themes (PW_CHANNEL=chrome to use installed Chrome)
```

CI (`.github/workflows/ci.yml`) runs the audit and all of the above on every push and PR. `.github/workflows/publish-site.yml` handles site publishing. The MADR template's four `0005-example.md` placeholder links are the only accepted link failures.

## Commit, push, publish

- Commits: SSH-signed, present-tense imperative titles, trailer `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` for Claude-assisted work; stage files by path; do not sweep in unrelated changes.
- `git push origin main` pushes to all configured push URLs (GitHub org mirror and GitLab; check `git remote -v`).
- If anything under `architecture-decision-record.github.io/` changed, publish the subtree (`spec/website.md#publishing`):
  `git subtree push --prefix=architecture-decision-record.github.io git@github.com:architecture-decision-record/architecture-decision-record.github.io.git main`
- Never force-push or rewrite history unless explicitly asked; if the user says hold off, hold off. Report commit hash, push result, and subtree range; do not claim the site redeployed unless checked.
- The working tree is often shared with other sessions and may hold uncommitted work: check `git status` before staging.

## Reviewing a contributor PR

`AGENTS/review.md` is canonical. In short: is the change English-first in `en-001` (or README-only prose/link edits)? Do new templates/examples have index links, symlinks, and README entries? Are generated files regenerated, not hand-edited? Do the audit and CI checks pass? Is any new external tool genuinely ADR-related, with license and a one-line factual description? No unrelated reformatting.

## Pitfalls

- Older notes (and an earlier version of this skill) said "no CI, no build step, no CONTRIBUTING.md": that is no longer true; there is a spec, CI, a site build, and CONTRIBUTING.md.
- Copying `README.md` instead of symlinking breaks the audit.
- Forgetting to add a new locale to `LOCALES` or the locale index leaves it off the site picker.
- Counts hard-coded in `AGENTS.md` and spec can lag the real tree; trust `ls` and the audit, then fix the doc.
