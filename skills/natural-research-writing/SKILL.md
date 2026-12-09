---
name: natural-research-writing
description: Researches a topic on the web and writes it up in whatever format the user asks for (blog post, article, newsletter, email, report, seminar paper, LinkedIn or social post, web or product copy, summary) so that it reads like a careful human wrote it, not an AI. The result is specific, sourced and natural in rhythm, with no chatbot clichés and with native typography. Covers Croatian, English, German, Spanish, French and Italian in depth, and other languages through extra web research. Always writes in the language the user writes in unless asked otherwise. Use this skill whenever the user wants a researched piece of writing, asks for text that "doesn't sound like AI/ChatGPT", wants a draft humanised or de-AI-ed, or says things like "istraži i napiši", "napiši članak/blog/mail o…", "da ne zvuči kao AI", "recherchiere und schreib", "investiga y escribe", "écris un article sur", "scrivi un articolo su". Use it even when they don't mention AI or research but clearly need a fact-based text for real readers.
---

# Natural research writing

Turn a topic into a finished text for real readers: brief → research → plan → draft in the target language → language pass → checker → final read → deliver.

The aim is a text a knowledgeable person would be glad to sign. What makes text "sound like AI" is mostly empty writing: generic claims, inflated importance, padding, formulaic structure and foreign typography. So the fix is substance and craft, not disguise. If you only swap words, the text grows new tells. If you add real specifics and cut padding, the tells disappear along with the reason they were there.

## Boundaries

- **Don't invent** facts, numbers, quotes, studies, sources, customer stories or first-person experiences. Every claim in the final text must trace back to your research notes or to the user. If the piece needs the user's own experience or company details (a personal blog, cover letter, opinion post, company blog), ask for them, or write in a voice that doesn't claim them.
- **No detector tricks**: deliberate typos, odd Unicode, homoglyphs, random synonym swaps. They make the text worse, and the audience is a human reader, not a detector.
- This skill doesn't remove watermarks or metadata. It also doesn't help hide AI use where a school, employer, publisher or law requires disclosure. If the user's situation clearly involves such a rule (coursework; news or public-interest publishing in the EU under Art. 50 of the AI Act), mention it in one sentence and carry on.

## 1. Pin down the brief

Settle these from the request. Ask only when something essential is missing and has no sensible default; one short round at most. Otherwise choose, and say what you assumed in your final message.

- **Output language.** The language the user wrote the request in, unless they name another ("napiši na njemačkom"). Everything in the deliverable is in that language: headings, captions, the source list.
- **Format and length.** If no length is given, use what the format usually has (see `references/formats.md`).
- **Reader and register.** Who reads it, and how they are addressed: ti/Vi, du/Sie, tu/vous, tú/usted, tu/Lei, formal or informal.
- **Purpose.** Inform, persuade, recommend or announce. This decides whether the text takes a position.
- **What only the user knows.** Their company, prices, experience, names. Don't fill these in yourself.

## 2. Research

Use whatever web tools this environment has: a web search tool, a page-fetch tool or a fetch subagent, or a search or scraping connector. If one is paid per call, keep the number of calls proportionate. If there is no web access, say so, and work from the material the user provides, marking which facts still need checking.

- **Search in the target language and in English.** Local sources carry local facts (prices, laws, subsidies, institutions, terminology). English sources often hold the primary studies.
- **Prefer primary sources** (the law itself, official statistics, the study, the agency's page) over SEO summaries, which copy each other and are often AI-written.
- **Mind the date.** For laws, prices, subsidies or technology, prefer sources from the last 12 months, check whether anything changed since, and give "as of <month year>" where it helps the reader.
- **Cross-check every number that carries the argument** in two independent sources. If they disagree, give the range or follow the more authoritative source.
- **Scale the effort:** about 3–5 sources for an email or post, 5–10 for an article or newsletter, more for a report. Stop when new searches stop adding facts.
- **Keep notes in a scratch file** as you go: fact, source title, URL, date. Put notes and drafts in a new folder of their own for this task (for example one named after the topic), never in a generic `notes.md` or `draft.md` that another task running at the same time could overwrite. Collect specifics: numbers with units, names, places, dates, real examples, and a short quote from a named person if there is a good one. These specifics are what will make the text read human.

## 3. Plan

- Decide the one thing the reader should take away, and what they would ask next.
- Pick the strongest concrete opening from your notes: a fact, a number, a scene or a sharp question.
- Let the format decide the structure, not habit. An email has no headings. A 600-word blog needs 0–3 subheadings. A newsletter piece is prose. Use a list only for things that are really lists.

## 4. Draft directly in the target language

Write in the target language from the first sentence. Translating an English draft produces calques, which are the most common tell in non-English AI text.

- **Lead with substance.** No description of "today's world", no announcement of what the article will do.
- **Prefer the specific to the general**: a number, a name, a place, a date, an example. Apply the "ten other topics" test to each paragraph: if it could appear in an article on another subject, it needs a specific or it should go.
- **Use plain verbs** (is, has, costs, used, said). Repeat the key noun rather than cycling synonyms.
- **Vary the shape.** Paragraphs of different lengths. A short sentence after a long one when the thought calls for it, without a mechanical pattern.
- **Take a position** where the genre needs one (advice, recommendation, opinion). In reporting, attribute each view to a named source.
- **Attribute in the way the format allows**: "prema podacima DZS-a (2025.)", a link in a blog, a brief mention in an email.
- **End when you're done**: the last useful point, a concrete next step, or a real open question. No recap.

## 5. Language pass

Read `references/universal.md`, then the file for the target language: `references/hr.md`, `en.md`, `de.md`, `es.md`, `fr.md` or `it.md`. Apply their typography (quotation marks, dashes, number formats, headings, email greetings) and their lists of phrases and calques. These differ by language in ways that matter. A Spanish raya, a German Halbgeviertstrich and an English em dash are three different conventions, and Croatian has none of the English em dash.

If the target language has no file, or you're unsure about a rule (a dash or quote convention, whether a phrase sounds machine-made there, a regional variant), follow `references/other-languages.md`. Search the web for the language's own norms and its AI-writing tells, and keep going until one official authority states the rule or two independent sources agree. Note what you found for the final message.

## 6. Run the checker

Save the draft to a file and run:

```bash
python3 <skill-dir>/scripts/check_tells.py draft.md --lang <code>
```

Use `--lang auto` if unsure. For another language, add `--phrases <file>` with a list you built (format in `references/other-languages.md`).

- Fix everything marked **HIGH**. Fix **MED** unless there's a reason. Treat **LOW** as hints.
- Run it again after editing.
- The script reads surface patterns only. A text can score zero and still be generic, so the final read matters more. Don't chase a zero by swapping synonyms, and don't break good sentences to satisfy a rhythm number.

## 7. Final read, as the intended reader

1. Would this reader (a homeowner, a skeptical manager, a five-person marketing team) learn something concrete they didn't know?
2. Does every number and name trace back to the notes? Is anything about the user or their company stated that they didn't tell you?
3. Does the opening start with substance, and does the ending stop without a recap?
4. Is the typography native for this language?
5. Read the first and last paragraphs aloud. Would a person say this?

## 8. Deliver

- **The text** in the requested format. By default it goes in the chat as Markdown, but use no Markdown for emails or social posts meant to be pasted. If the user wants a file (.docx, .pdf, Google Doc), save it with the matching document skill or tool.
- **Sources.** Articles, blogs and reports get a short source list at the end, in the target language (Izvori / Sources / Quellen / Fuentes / Fonti), or inline links. Emails and social posts keep sources out of the text; list them after it in your message.
- **A short note to the user**, in their language and outside the deliverable: assumptions you made, facts they should confirm (especially about themselves), anything you looked up about the language's rules, and any checker flag you left on purpose. Keep meta-commentary out of the text itself.

## Rewriting an existing draft

If the user hands you a draft to "humanise":
- Skip broad research, but verify any facts that look shaky.
- Keep the author's meaning, facts and good sentences. Not every sentence needs changing.
- Run steps 4–7, then deliver the rewritten text and, if useful, a few lines on the main changes.

## Files

- `references/universal.md`: cross-language tells, over-corrections to avoid, and what human writing has. Read it for every task.
- `references/hr.md`, `en.md`, `de.md`, `es.md`, `fr.md`, `it.md`: typography, letter conventions, phrases with alternatives, and calques for each language.
- `references/other-languages.md`: how to research a language or rule not covered here, and when to stop.
- `references/formats.md`: how blogs, newsletters, emails, posts, reports and copy are actually written.
- `scripts/check_tells.py`: the checker. `scripts/phrases/<lang>.txt` holds the phrase lists (`weight ¦ category ¦ regex ¦ hint`), which you can extend.
