# public-agent-skills

A growing collection of [Claude Agent SDK](https://docs.claude.com/en/api/agent-sdk/overview) skills and plugins — task-specific bundles of instructions, scripts, and references that make Claude better at a particular job.

Skills live as folders under this repo's root. Each one has a `SKILL.md` with YAML frontmatter that Claude reads to decide when to use it.

## What's a skill?

A skill is a directory containing a `SKILL.md` file plus any helper scripts or references the workflow needs. Claude loads the skill's name and description at all times, and reads the full body when the description matches the user's request. From the [Claude docs](https://docs.claude.com/en/api/agent-sdk/skills):

> Skills are folders with instructions, scripts, and resources that Claude loads on demand to handle specialized tasks.

In practice, a good skill captures a workflow you've done well at least once, so Claude does it well every time after.

## Skills in this repo

| Skill | What it does |
| --- | --- |
| [`extract-13f-holdings`](extract-13f-holdings/) | Pulls an institutional manager's most recent Form 13F-HR from SEC EDGAR and produces a clean Excel spreadsheet with the full position-level data. Built-in tie-out to the SEC cover page so the data is verified before delivery. Handles Cowork's sec.gov network block via Claude in Chrome. |

More to come.

## Installing a skill

Pick the surface that matches how you use Claude:

### Claude Code

Skills installed in your user skills folder are available in every Claude Code session.

```bash
git clone https://github.com/djlobo/public-agent-skills.git
mkdir -p ~/.claude/skills
cp -r public-agent-skills/extract-13f-holdings ~/.claude/skills/
```

The skill becomes available the next time you start `claude`.

### Claude Cowork (desktop app)

Same idea — drop the skill into your user skills folder:

```bash
git clone https://github.com/djlobo/public-agent-skills.git
mkdir -p ~/.claude/skills
cp -r public-agent-skills/extract-13f-holdings ~/.claude/skills/
```

Restart Cowork to pick up the new skill.

### Try it without installing

You can also point Claude at any of these skill folders directly during a conversation — open the folder in Cowork's selected directory, and tell Claude "use the skill in `extract-13f-holdings/`". Claude will read the SKILL.md and follow it.

## Repo conventions

Each skill in this repo follows the same shape:

```
skill-name/
├── SKILL.md           # required — instructions + YAML frontmatter (name, description)
├── LESSONS.md         # optional — accumulated blockers and workarounds, append-only
├── scripts/           # reusable helpers (Python, JS, shell)
├── references/        # docs, schemas, URL patterns Claude reads on demand
└── runs/              # output directory (typically gitignored)
```

A few patterns worth knowing:

**The triggering description is the only thing Claude always sees.** It needs to clearly describe *when* the skill should fire. Skills that aren't triggering on relevant requests usually have descriptions that are too narrow or too abstract. See [Anthropic's skill-creator guide](https://github.com/anthropics/claude-skills/tree/main/skill-creator) for the full pattern.

**LESSONS.md is for institutional memory.** Anything Claude figures out the hard way during a real run — network blocks, undocumented API quirks, output guards that silently truncate large payloads — gets appended here. The skill's instructions tell Claude to read it first every run, so each invocation gets sharper.

**Scripts beat re-derivation.** If three different runs all wrote a similar helper, that helper belongs in `scripts/`. The skill should reference it by relative path so Claude uses it instead of rebuilding it each time.

## Contributing

If you've built a skill that works well, PRs welcome. Suggested checklist:

- `SKILL.md` has clear name + description frontmatter, and the description is "pushy" enough to trigger on indirect requests
- No personal context (file paths, email addresses, internal company names) in any file
- Scripts are portable — no hardcoded paths, take inputs as arguments or read from a config
- Include a `LESSONS.md` if there are non-obvious gotchas
- Test the skill end-to-end at least once before opening the PR

## License

MIT — see [LICENSE](LICENSE).
