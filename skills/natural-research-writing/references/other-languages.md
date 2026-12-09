# Languages without a reference file, and anything you're unsure about

The user asked for this explicitly: when a language difference matters and you're not sure, go to the web and keep looking until you are. Do this for:
- any output language other than hr, en, de, es, fr, it;
- any rule in a covered language you're not sure about (a dash or quote convention in a special context, a phrase you suspect sounds machine-made, a regional variant such as Austrian German, Swiss German without ß, Latin American Spanish, Canadian French or Brazilian Portuguese).

## What to find out

1. **Typography.** Quotation marks (first and nested level); which dash, if any, is used for asides, and whether it takes spaces; spacing before punctuation; decimal and thousands separators; the space before % and currency; date format; capitalisation in headings.
2. **Letters and emails.** Greeting punctuation and whether the next line starts lowercase; usual greetings and closings at each formality level; formal and informal address.
3. **AI tells in that language.** Lists of phrases people associate with ChatGPT-style text, structural habits, and calques from English.
4. **Interference.** Neighbouring languages that models confuse with this one (Croatian/Serbian/Bosnian, Czech/Slovak, Portuguese PT/BR, Norwegian Bokmål/Danish), and which forms belong to which.

## How to search

Search in the target language, because the native discussions are better than translated ones. Query patterns:
- "[language word for typical] ChatGPT [phrases|expressions|words]", e.g. Polish "typowe zwroty ChatGPT", Portuguese "expressões típicas do ChatGPT", Dutch "typische ChatGPT-zinnen", Slovenian "značilne fraze ChatGPT", Czech "typické fráze ChatGPT", Swedish "typiska ChatGPT-fraser"
- "how to recognise AI-written text" in the language, e.g. "jak rozpoznać tekst napisany przez AI", "como identificar texto escrito por IA"
- the official authority plus the specific rule, e.g. "[authority] cudzysłów", "[authority] myślnik spacja"

Language authorities to prefer:

| Language | Authority |
|---|---|
| Polish | Rada Języka Polskiego; PWN (sjp.pwn.pl, poradnia) |
| Portuguese | Ciberdúvidas da Língua Portuguesa; Priberam; ABL (Brazil) |
| Dutch | Taaladvies.net (Taalunie); Onze Taal |
| Czech | Ústav pro jazyk český, Internetová jazyková příručka |
| Slovak | Jazykovedný ústav Ľ. Štúra |
| Slovenian | ZRC SAZU, Fran / Pravopis |
| Serbian | Matica srpska, Pravopis srpskoga jezika |
| Bosnian | Institut za jezik Sarajevo |
| Swedish | Språkrådet / Isof |
| Danish | Dansk Sprognævn |
| Norwegian | Språkrådet |
| Finnish | Kotus (Kielitoimiston ohjepankki) |
| Hungarian | MTA Nyelvtudományi Intézet / helyesiras.mta.hu |
| Romanian | Institutul de Lingvistică "Iorgu Iordan – Al. Rosetti", DOOM |
| Greek | Κέντρο Λεξικολογίας / Τριανταφυλλίδης |
| Turkish | Türk Dil Kurumu |

## When to stop

Accept a rule when **one official authority** states it, or **two independent sources** agree. Content farms and translated "humanizer" blogs repeat each other and count as one source between them. If sources conflict, follow the authority. If there is no authority, follow the majority of native publications, and tell the user which rule you chose.

## Use what you learned

- Apply it to the draft.
- For the checker, save a phrase list in the same format as `scripts/phrases/hr.txt` (`weight ¦ category ¦ regex ¦ hint`) to a scratch file, and run:
  `python3 scripts/check_tells.py draft.md --lang <code> --phrases /path/to/<code>.txt`
  Even without a list, the language-neutral checks still run (rhythm, structure, symbols, bold, headings).
- Mention in your final message which rules you looked up and where, so the user can check them.
