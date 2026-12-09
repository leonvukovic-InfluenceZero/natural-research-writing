# natural-research-writing

A Claude skill that researches a topic on the web and turns what it finds into a finished text (a blog post, newsletter piece, email, LinkedIn post, report or product copy) that reads as if a person wrote it.

You ask in a language, and the whole text comes back in that language, written to that language's own conventions.

## What it does

1. **Brief.** Works out the topic, format, audience, length and output language. The output language is the language of your request unless you name another one.
2. **Research.** Searches the web in the target language and in English, prefers primary sources, notes dates and cross-checks numbers across sources.
3. **Plan and draft.** Writes directly in the target language, not as a translation from English, building the text around concrete facts, names, numbers and dates from the research.
4. **Language pass.** Revises the draft against two sets of rules: tells that give AI writing away in any language, and the typography, phrasing and register of the target language.
5. **Check.** Runs `scripts/check_tells.py`, a small checker that flags typical AI-writing patterns, then fixes what it finds.
6. **Deliver.** Returns the text, a list of sources with URLs, and a short note on assumptions and anything you should verify before publishing.

## Languages

These languages have their rules built in:

| Language | Built-in rules |
|---|---|
| Croatian | IHJJ typography: „…” quotes, spaced en dash, `50 %`, `9. 12. 2026.`, letter conventions; calques and Serbian forms to avoid |
| English | em-dash and bold overuse, era vocabulary ("delve", "this matters because"), chatbot residue |
| German | „…“ quotes, Gedankenstrich vs. range dash, DIN 5008 spacing, anglicisms such as "in 2026" |
| Spanish | RAE: « » quotes, raya for asides, opening ¿ ¡, colon after a salutation |
| French | « » with non-breaking spaces, space before ; : ! ?, `1 000`, `80 %` |
| Italian | quote consistency, dash overuse, lowercase after a greeting comma |

For any other language, the skill looks up that language's authority, such as its language institute or style guide, before writing. It accepts a rule once one authority or two independent sources confirm it.

## The checker

```bash
python3 skills/natural-research-writing/scripts/check_tells.py draft.md --lang en
```

- **Input:** `--lang` takes `hr`, `en`, `de`, `es`, `fr`, `it`, another language code, or `auto`.
- **Output:** `--json` gives machine-readable output, and `--phrases FILE` adds your own pattern list.
- **What it flags:** stock phrases, em-dash density, wrong quotation marks for the language, bold and "**Label:** text" formatting, emoji, Title Case headings, uniform sentence and paragraph length, and lists of three.
- **Severity:** findings are graded HIGH, MED or LOW.

The checker is advisory. It always exits 0, and a flag is a prompt to look again, not a verdict.

## Install

### Claude Code (plugin)

```
/plugin marketplace add leonvukovic-InfluenceZero/natural-research-writing
/plugin install natural-research-writing@natural-research-writing
```

### Claude apps (claude.ai, desktop)

Download [`dist/natural-research-writing.skill`](dist/natural-research-writing.skill) and upload it as a skill in Claude's settings.

### Manual

Copy `skills/natural-research-writing/` into `~/.claude/skills/`.

## Example requests

- "Research the latest evidence on the four-day work week and write a ~500 word piece for our HR newsletter. Make it sound like a person wrote it."
- „Istraži i napiši blog članak od 600 riječi o tome isplati li se dizalica topline. Da ne zvuči kao AI.”
- „Recherchier, was sich durch den AI Act geändert hat, und schreib eine kurze E-Mail an mein Team.“
- « Fais des recherches et écris un post LinkedIn de 180 mots sur le télétravail. »

## What it deliberately does not do

- It does not invent facts, quotes, studies, customer stories or first-person experiences. Where a text needs your own experience or company details, it asks you for them or writes in a voice that doesn't claim them.
- It does not remove watermarks or provenance data (such as C2PA or SynthID), and it has no tricks for fooling AI detectors. The aim is good, natural writing, not hiding where a text came from.
- Where disclosure rules apply, such as Art. 50 of the EU AI Act, it mentions them.

## Layout

```
.claude-plugin/            plugin and marketplace manifests
dist/                      packaged .skill file for the Claude apps
skills/natural-research-writing/
  SKILL.md                 workflow
  references/              universal tells, per-language rules, formats
  scripts/check_tells.py   checker
  scripts/phrases/*.txt    phrase lists (weight ¦ category ¦ regex ¦ hint)
```
