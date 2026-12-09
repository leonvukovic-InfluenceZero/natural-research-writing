#!/usr/bin/env python3
"""
check_tells.py - flags patterns that make a text read as machine-written.

Advisory only: every hit is a prompt to look again, not a verdict. Humans use
all of these patterns too; what gives a text away is a pile-up of them.

Usage:
    python3 check_tells.py draft.md --lang hr
    python3 check_tells.py draft.md --lang auto --json
    cat draft.txt | python3 check_tells.py - --lang de

Languages with built-in rules: hr, en, de, es, fr, it. Any other code still gets
the language-neutral checks (rhythm, structure, symbols); add a phrase list in
scripts/phrases/<code>.txt to cover it fully. Phrase-list format, one per line:
    weight ¦ category ¦ regex ¦ hint
weight 3 = strong tell, 2 = medium, 1 = mild (reported only when repeated).
Category "negpar" marks "not X but Y" frames, which are counted together.
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from dataclasses import dataclass, field, asdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
PHRASE_DIR = HERE / "phrases"

HIGH, MED, LOW = "HIGH", "MED", "LOW"
ORDER = {HIGH: 0, MED: 1, LOW: 2}

WORD_RE = re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*|\d+(?:[.,]\d+)*")
LETTERS = r"[^\W\d_]"

STOPWORDS = {
    "hr": "je i u na da se za od su kao ili što koji koja koje nije ali to može bi smo ste već li također".split(),
    "en": "the and of to is in that it for with as are this be was have not but by on".split(),
    "de": "der die das und ist nicht mit ein eine zu den auf sich auch es im für dem sie wir".split(),
    "es": "el la de que y en los las por con una es del se para no lo como más pero".split(),
    "fr": "le la les de des et est une que pour dans pas qui sur au du ce il nous vous".split(),
    "it": "il la di che e è per una non con del gli della sono si alla anche come più".split(),
}

ABBREVIATIONS = set(
    """npr tj itd sl dr mr prof god str br tzv odn usp sv mn ing dipl
    bzw ca evtl ggf inkl nr vgl usw zb dh od u.a sog
    etc e.g i.e vs mr mrs ms st no approx p pp jr sr
    sra sres ud uds pág aprox núm pp
    mme mlle cf env ex
    dott sig ecc pag es""".split()
)

# Symbols that people almost never type but chat models scatter around.
ODD_SYMBOLS = {
    "→": "arrow", "⇒": "arrow", "≈": "almost-equal sign", "─": "box-drawing line",
    "⚠": "warning sign", "✅": "check-mark emoji", "✔": "check mark", "❌": "cross-mark emoji",
    "✨": "sparkles emoji", "🚀": "rocket emoji", "💡": "light-bulb emoji", "📌": "pin emoji",
    "👉": "pointing-finger emoji", "🔥": "fire emoji", "⭐": "star emoji", "★": "star",
    "🎯": "target emoji", "📈": "chart emoji", "🧠": "brain emoji", "🔑": "key emoji",
}
KEYCAP_RE = re.compile("[0-9#*]️?⃣")
EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F000-\U0001F2FF]"
)

DASH_RULES = {
    # em: what to say about an em dash; punct_per_1000: dash-as-punctuation density that reads as overuse
    "hr": {"em": (HIGH, "Croatian has no em dash: use a spaced crtica ' – ', a comma or a full stop"),
           "spaced_hyphen": (MED, "a spaced hyphen ' - ' is a spojnica used as a dash: write the crtica ' – ' or rephrase"),
           "punct_per_1000": 3.0},
    "de": {"em": (HIGH, "German uses the spaced Halbgeviertstrich ' – ' as Gedankenstrich, not the English em dash"),
           "spaced_hyphen": (MED, "spaced hyphen ' - ' used as a dash: write ' – ' or rephrase"),
           "punct_per_1000": 2.5},
    "en": {"em": None,
           "spaced_hyphen": (LOW, "spaced hyphen ' - ' used as a dash"),
           "punct_per_1000": 2.0},
    "es": {"em": None,
           "spaced_hyphen": (MED, "guion con espacios usado como raya: usa la raya pegada al inciso (—así—) o comas"),
           "punct_per_1000": 3.0},
    "fr": {"em": None,
           "spaced_hyphen": (MED, "trait d'union espacé utilisé comme tiret : écris ' – ' ou reformule"),
           "punct_per_1000": 3.0},
    "it": {"em": None,
           "spaced_hyphen": (MED, "trattino breve con spazi usato come lineetta: usa ' – ' o riformula"),
           "punct_per_1000": 2.0},
}
DEFAULT_DASH_RULE = {"em": None, "spaced_hyphen": (LOW, "spaced hyphen used as a dash"), "punct_per_1000": 2.5}

LIST_CONJ = {
    "hr": r"i|te|ili", "en": r"and|or", "de": r"und|oder", "es": r"y|e|o|u",
    "fr": r"et|ou", "it": r"e|ed|o",
}
DEFAULT_CONJ = r"and|or|i|und|y|et|e"

TITLECASE_SMALL = {
    "de": {"für", "und", "mit", "von", "der", "die", "das", "im", "in", "zu", "auf", "bei", "mehr", "oder", "am", "vom", "zum", "zur", "ohne", "über", "nach"},
}


@dataclass
class Finding:
    level: str
    kind: str
    message: str
    line: int | None = None
    excerpt: str | None = None


@dataclass
class Block:
    kind: str          # para | heading | bullet | table | quote
    line: int          # 1-based line where it starts
    raw: str
    text: str = ""     # cleaned text


@dataclass
class Report:
    lang: str
    words: int = 0
    sentences: int = 0
    paragraphs: int = 0
    stats: dict = field(default_factory=dict)
    findings: list = field(default_factory=list)


# ---------------------------------------------------------------- parsing

def parse_blocks(text: str) -> list[Block]:
    blocks: list[Block] = []
    in_code = False
    para: list[str] = []
    para_start = 0

    def flush():
        nonlocal para
        if para:
            blocks.append(Block("para", para_start, " ".join(s.strip() for s in para)))
            para = []

    for i, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            flush()
            in_code = not in_code
            continue
        if in_code:
            continue
        if not stripped:
            flush()
            continue
        if re.match(r"^#{1,6}\s+", stripped):
            flush()
            blocks.append(Block("heading", i, re.sub(r"^#{1,6}\s+", "", stripped)))
            continue
        if re.match(r"^([-*+•–]|\d{1,2}[.)])\s+", stripped):
            flush()
            blocks.append(Block("bullet", i, re.sub(r"^([-*+•–]|\d{1,2}[.)])\s+", "", stripped)))
            continue
        if stripped.startswith("|"):
            flush()
            blocks.append(Block("table", i, stripped))
            continue
        if re.fullmatch(r"[-*_=]{3,}", stripped):
            flush()
            continue
        if stripped.startswith(">"):
            stripped = stripped.lstrip("> ").strip()
        if not para:
            para_start = i
        para.append(stripped)
    flush()
    for b in blocks:
        b.text = clean_inline(b.raw)
    return blocks


def clean_inline(s: str) -> str:
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", s)            # images
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)         # links -> text
    s = re.sub(r"<https?://[^>]+>", " ", s)
    s = re.sub(r"https?://\S+", " ", s)
    s = re.sub(r"`[^`]*`", " ", s)
    s = re.sub(r"(\*\*|__)(.+?)\1", r"\2", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\1", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def words_in(s: str) -> list[str]:
    return WORD_RE.findall(s)


SENT_BOUNDARY = re.compile(
    r"(?<=[.!?…])[\"»”“’')\]]*\s+(?=[„\"«“¿¡(\[—–-]?\s?[A-ZÀ-ÖØ-ÞČĆŠŽĐ0-9])"
)


def split_sentences(text: str) -> list[str]:
    parts = SENT_BOUNDARY.split(text)
    merged: list[str] = []
    for part in parts:
        if merged and _ends_with_abbrev(merged[-1]):
            merged[-1] = merged[-1] + " " + part
        else:
            merged.append(part)
    return [p.strip() for p in merged if p.strip()]


def _ends_with_abbrev(chunk: str) -> bool:
    m = re.search(r"(\S+)\.$", chunk.strip())
    if not m:
        return False
    tok = m.group(1).lower().strip("(\"„«“")
    if tok in ABBREVIATIONS:
        return True
    if re.fullmatch(LETTERS, tok):           # initials, z. B., d. h.
        return True
    if re.fullmatch(r"\d{1,2}", tok):        # ordinals and day numbers: 1. August, 9. prosinca
        return True
    return False


def detect_lang(text: str) -> str:
    toks = [w.lower() for w in words_in(text)]
    if not toks:
        return "en"
    scores = {lang: sum(1 for t in toks if t in set(sw)) for lang, sw in STOPWORDS.items()}
    if re.search(r"[čćđšž]", text.lower()):
        scores["hr"] += len(toks) * 0.05
    if re.search(r"[äöüß]", text.lower()):
        scores["de"] += len(toks) * 0.03
    if re.search(r"[ñ¿¡]", text):
        scores["es"] += len(toks) * 0.03
    return max(scores, key=scores.get)


# ---------------------------------------------------------------- phrase lists

@dataclass
class Phrase:
    weight: int
    category: str
    pattern: re.Pattern
    hint: str
    source: str


def load_phrases(lang: str, extra: list[str] | None = None) -> list[Phrase]:
    out: list[Phrase] = []
    paths = [PHRASE_DIR / f"{lang}.txt"] + [Path(p) for p in (extra or [])]
    for path in paths:
        if not path.exists():
            if path.parent != PHRASE_DIR:
                print(f"warning: phrase list not found: {path}", file=sys.stderr)
            continue
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            cols = [c.strip() for c in line.split("¦")]
            if len(cols) < 3:
                print(f"warning: {path.name}:{n} needs: weight ¦ category ¦ regex ¦ hint", file=sys.stderr)
                continue
            try:
                pat = re.compile(cols[2], re.IGNORECASE)
            except re.error as e:
                print(f"warning: {path.name}:{n} bad regex: {e}", file=sys.stderr)
                continue
            out.append(Phrase(int(cols[0]), cols[1], pat, cols[3] if len(cols) > 3 else "", f"{path.name}:{n}"))
    return out


# ---------------------------------------------------------------- checks

def check_phrases(blocks, phrases, n_words, rep: Report):
    hits: dict[int, list[tuple[int, str]]] = {}
    for idx, ph in enumerate(phrases):
        for b in blocks:
            if b.kind == "table":
                continue
            for m in ph.pattern.finditer(b.text):
                hits.setdefault(idx, []).append((b.line, m.group(0)))
    negpar = 0
    mild_total = 0
    for idx, found in hits.items():
        ph = phrases[idx]
        if ph.category == "negpar":
            negpar += len(found)
            continue
        if ph.weight == 1:
            mild_total += len(found)
        if ph.weight == 1 and len(found) < 2:
            continue
        level = {3: HIGH, 2: MED, 1: LOW}.get(ph.weight, LOW)
        lines = sorted({ln for ln, _ in found})
        distinct = []
        for _, m in found:
            if m.lower() not in [d.lower() for d in distinct]:
                distinct.append(m)
        shown = ", ".join(f"“{d}”" for d in distinct[:4])
        count = f" ({len(found)} hits)" if len(found) > 1 else ""
        rep.findings.append(Finding(
            level, f"phrase:{ph.category}",
            f"{shown}{count} — {ph.hint}".strip(" —"),
            lines[0], ", ".join(str(l) for l in lines[:8]),
        ))
    if negpar:
        lines = sorted({ln for idx, f in hits.items() if phrases[idx].category == "negpar" for ln, _ in f})
        level = MED if negpar >= 2 else LOW
        rep.findings.append(Finding(level, "structure:not-x-but-y",
            f"{negpar} contrast frame(s) of the 'not X but Y' type. One can be a choice; two or more read as a formula. State the point directly.",
            lines[0], ", ".join(map(str, lines[:8]))))
    rep.stats["mild_phrase_hits"] = mild_total
    if n_words and mild_total >= 5 and mild_total / n_words * 1000 > 8:
        rep.findings.append(Finding(MED, "phrase:density",
            f"{mild_total} mild stock words ({mild_total / n_words * 1000:.1f} per 1000 words). Individually harmless; together they flatten the voice."))


def check_dashes(blocks, lang, n_words, rep: Report):
    rule = DASH_RULES.get(lang, DEFAULT_DASH_RULE)
    em_lines, spaced_hy_lines, punct_dashes = [], [], 0
    spaced_em_es, semirraya_es = [], []
    for b in blocks:
        if b.kind in ("table",):
            continue
        t = b.text
        dialogue = lang in ("es", "fr", "it") and re.match(r"^[—–]\s?", b.raw.strip())
        t_no_ranges = re.sub(r"(?<=\d)\s?[–—-]\s?(?=\d)", " ", t)
        n_em = t_no_ranges.count("—")
        n_en = t_no_ranges.count("–")
        if b.kind == "para" and dialogue:
            n_em = max(0, n_em - 1)
            n_en = max(0, n_en - 1)
        if n_em:
            em_lines.append(b.line)
        punct_dashes += n_em + n_en
        if b.kind != "bullet" and re.search(r"\s-\s", t_no_ranges):
            spaced_hy_lines.append(b.line)
            punct_dashes += len(re.findall(r"\s-\s", t_no_ranges))
        if lang == "es":
            if re.search(r"\s—\s", t):
                spaced_em_es.append(b.line)
            if re.search(r"\s–\s", t_no_ranges):
                semirraya_es.append(b.line)
    if em_lines and rule.get("em"):
        lvl, msg = rule["em"]
        rep.findings.append(Finding(lvl, "typography:em-dash", f"{len(em_lines)} block(s) with an em dash “—”. {msg}.", em_lines[0], ", ".join(map(str, em_lines[:10]))))
    if spaced_hy_lines and rule.get("spaced_hyphen"):
        lvl, msg = rule["spaced_hyphen"]
        rep.findings.append(Finding(lvl, "typography:hyphen-as-dash", msg, spaced_hy_lines[0], ", ".join(map(str, spaced_hy_lines[:10]))))
    if spaced_em_es:
        rep.findings.append(Finding(MED, "typography:raya",
            "Raya con espacios a ambos lados (estilo inglés). En español la raya va pegada al inciso: «la fidelidad —cualidad que valoraba— era…».",
            spaced_em_es[0], ", ".join(map(str, spaced_em_es[:10]))))
    if semirraya_es:
        rep.findings.append(Finding(MED, "typography:semirraya",
            "Semirraya «–» usada como signo de puntuación: no pertenece a la ortografía española (RAE). Usa la raya (—inciso—), comas o paréntesis.",
            semirraya_es[0], ", ".join(map(str, semirraya_es[:10]))))
    if n_words and (n_words >= 150 or punct_dashes >= 3):
        density = punct_dashes / n_words * 1000
        rep.stats["dashes_per_1000_words"] = round(density, 2)
        if density > rule["punct_per_1000"] and punct_dashes >= 2:
            rep.findings.append(Finding(MED, "typography:dash-overuse",
                f"{punct_dashes} dashes used as punctuation ({density:.1f} per 1000 words). People use them sparingly; swap most for a comma, colon, full stop or parentheses."))


def check_quotes(blocks, lang, rep: Report):
    straight, eng_open, fr_space, low_close, mixed = [], [], [], [], set()
    for b in blocks:
        if b.kind == "table":
            continue
        t = b.raw
        if '"' in re.sub(r"`[^`]*`|\]\([^)]*\)", "", t):
            straight.append(b.line)
            mixed.add("straight")
        if re.search(r"(^|[\s(\[])“", t):
            eng_open.append(b.line)
            mixed.add("curly-en")
        if "„" in t:
            mixed.add("low")
        # „ opens in both hr and de; the closing mark differs (hr ”, de “)
        if lang == "hr" and re.search(r"„[^„“”\n]{0,300}“", t):
            low_close.append(b.line)
        if lang == "de" and re.search(r"„[^„“”\n]{0,300}”", t):
            low_close.append(b.line)
        if "«" in t or "»" in t:
            mixed.add("guillemets")
        if lang == "fr" and (re.search(r"«[^\s  ]", t) or re.search(r"[^\s  ]»", t)):
            fr_space.append(b.line)

    want = {
        "hr": "„…” (or »…«)", "de": "„…“ (or »…«)", "fr": "« … »",
        "es": "«…» (RAE: first choice; “…” for quotes inside quotes)", "it": "«…» or “…”, one style throughout",
    }
    if lang in ("hr", "de", "fr") and straight:
        rep.findings.append(Finding(MED, "typography:quotes", f"Straight quotes \"…\" — this language writes {want[lang]}.", straight[0], ", ".join(map(str, straight[:10]))))
    if lang in ("hr", "de") and eng_open:
        rep.findings.append(Finding(MED, "typography:quotes", f"English-style opening quote “ — write {want[lang]}.", eng_open[0], ", ".join(map(str, eng_open[:10]))))
    if lang == "fr" and eng_open:
        rep.findings.append(Finding(MED, "typography:quotes", "Guillemets anglais “ ” — en français : « … » avec espaces insécables.", eng_open[0], ", ".join(map(str, eng_open[:10]))))
    if lang == "fr" and fr_space:
        rep.findings.append(Finding(LOW, "typography:quotes", "« » sans espace intérieure : « mot », pas «mot».", fr_space[0], ", ".join(map(str, fr_space[:10]))))
    if lang == "hr" and low_close:
        rep.findings.append(Finding(MED, "typography:quotes", "„…“ closes German-style — Croatian (IHJJ) writes „…” (closing quote high, shaped like 99).", low_close[0], ", ".join(map(str, low_close[:10]))))
    if lang == "de" and low_close:
        rep.findings.append(Finding(MED, "typography:quotes", "„…” closes Croatian-style — German writes „…“ (closing quote shaped like 66).", low_close[0], ", ".join(map(str, low_close[:10]))))
    if lang in ("es", "it") and straight:
        rep.findings.append(Finding(LOW, "typography:quotes", f"Straight quotes \"…\" — preferred: {want[lang]}.", straight[0], ", ".join(map(str, straight[:10]))))
    if lang in ("en", "es", "it") and len(mixed - {"guillemets"} if lang == "en" else mixed) > 1:
        rep.findings.append(Finding(LOW, "typography:quotes", f"Quote styles are mixed ({', '.join(sorted(mixed))}); pick one."))


def check_language_specific(blocks, lang, rep: Report, sentences, orig_text: str = ""):
    prose = [b for b in blocks if b.kind in ("para", "bullet", "heading")]
    if lang in ("hr", "de", "fr", "es"):
        bad = [b.line for b in prose if re.search(r"\d%", b.text)]
        if bad:
            rule = {"hr": "Hrvatski pravopis: bjelina između broja i znaka %, npr. 50 %",
                    "de": "Duden/DIN 5008: Leerzeichen vor %, z. B. 50 %",
                    "fr": "espace insécable avant % : 50 %",
                    "es": "RAE: el símbolo % se separa con espacio: 50 %"}[lang]
            rep.findings.append(Finding(LOW, "typography:percent", rule, bad[0], ", ".join(map(str, bad[:10]))))
    if lang == "fr":
        bad = []
        for b in prose:
            if re.search(rf"(?<=[{LETTERS[1:-1]}0-9»)])[;!?](\s|$)|(?<=[^\W\d_]|[»)])[:](\s|$)", b.text):
                bad.append(b.line)
        if bad:
            rep.findings.append(Finding(LOW, "typography:fr-spacing",
                "Espace (insécable) manquante avant ; : ! ? — « Pourquoi ? », « deux choses : »", bad[0], ", ".join(map(str, bad[:10]))))
        if any("..." in b.text for b in prose):
            rep.findings.append(Finding(LOW, "typography:ellipsis", "« ... » en trois points : utilise le caractère « … »."))
    if lang == "es":
        q_missing = [s for s in sentences if "?" in s and "¿" not in s]
        e_missing = [s for s in sentences if "!" in s and "¡" not in s]
        if q_missing:
            rep.findings.append(Finding(MED, "typography:es-question", f"{len(q_missing)} pregunta(s) sin «¿» de apertura.", excerpt=q_missing[0][:80]))
        if e_missing:
            rep.findings.append(Finding(MED, "typography:es-exclamation", f"{len(e_missing)} exclamación(es) sin «¡» de apertura.", excerpt=e_missing[0][:80]))
        first = next((b for b in blocks if b.kind == "para"), None)
        if first and re.match(r"^(Hola|Estimad[oa]s?|Querid[oa]s?|Buen[oa]s)\b[^:\n]{0,40},\s*$", first.raw.strip()):
            rep.findings.append(Finding(LOW, "typography:es-salutation", "En cartas y correos el saludo va seguido de dos puntos, no de coma: «Hola, equipo:».", first.line))
    if lang in ("hr", "it"):
        greet = {"hr": r"^(Poštovan\w*|Dragi|Draga|Drage|Dragi\w*|Cijenjen\w*|Bok|Zdravo|Pozdrav)\b[^\n]{0,60},\s*$",
                 "it": r"^(Gentil\w+|Egregi\w+|Car[oaie]|Ciao|Buongiorno|Salve)\b[^\n]{0,60},\s*$"}[lang]
        paras = [b for b in blocks if b.kind == "para"]
        for i, b in enumerate(paras[:-1]):
            if re.match(greet, b.raw.strip()):
                nxt = paras[i + 1].raw.strip()
                first = re.match(rf"{LETTERS}+", nxt)
                if first and first.group(0)[0].isupper() and first.group(0) not in ("Vi", "Vaš", "Vam", "Vas", "Vama", "Lei", "Le", "La", "Sua"):
                    msg = {"hr": "Iza obraćanja sa zarezom tekst se nastavlja malim početnim slovom (pravopis.hr 4.1.1: „Poštovani gospodine, / na Vaš upit…”).",
                           "it": "Dopo l'intestazione con la virgola si prosegue con la minuscola (Accademia della Crusca: „Gentile professoressa, / le scrivo…”)."}[lang]
                    rep.findings.append(Finding(LOW, "typography:salutation", msg, paras[i + 1].line))
                break
    if lang == "hr":
        m = re.search(r"^\s*S poštovanjem,\s*$", orig_text, re.M)
        if m:
            rep.findings.append(Finding(LOW, "typography:closing", "Iza „S poštovanjem” ne piše se zarez (IHJJ, Jezični savjetnik)."))
    if lang in ("hr", "de", "es", "fr", "it"):
        conj = {"hr": "i", "de": "und", "es": "y", "fr": "et", "it": "e"}[lang]
        ox = [b.line for b in prose if re.search(rf"{LETTERS}+,\s{LETTERS}+(?:\s{LETTERS}+)?,\s{conj}\s", b.text)]
        if ox:
            rep.findings.append(Finding(LOW, "typography:serial-comma",
                f"Comma before „{conj}“ at the end of a list (English serial comma). This language normally writes „X, Y {conj} Z“.", ox[0], ", ".join(map(str, ox[:10]))))
    if lang == "de":
        bad = [b.line for b in prose if re.search(r"\bin (19|20)\d\d\b", b.text)]
        if bad:
            rep.findings.append(Finding(MED, "calque:in-year", "„in 2026“ ist ein Anglizismus: „2026“ oder „im Jahr 2026“.", bad[0], ", ".join(map(str, bad[:10]))))


def check_headings(blocks, lang, n_words, rep: Report):
    heads = [b for b in blocks if b.kind == "heading"]
    if not heads:
        return
    tc = []
    for h in heads:
        ws = [w for w in re.findall(rf"{LETTERS}+", h.text)]
        if len(ws) < 3:
            continue
        rest = ws[1:]
        if lang == "de":
            small = TITLECASE_SMALL["de"]
            if any(w[0].isupper() and w.lower() in small for w in rest):
                tc.append(h.line)
        else:
            caps = sum(1 for w in rest if w[0].isupper())
            if caps / len(rest) >= 0.7:
                tc.append(h.line)
    if tc:
        lvl = LOW if lang == "en" else MED
        msg = ("Title Case headings. Fine if the publication's style asks for it; otherwise sentence case reads more natural."
               if lang == "en" else
               "Headings in English Title Case. This language capitalises only the first word (and proper nouns" + (" / nouns" if lang == "de" else "") + ").")
        rep.findings.append(Finding(lvl, "format:title-case", msg, tc[0], ", ".join(map(str, tc[:10]))))
    if len(heads) >= 3 and n_words / len(heads) < 90:
        rep.findings.append(Finding(LOW, "format:heading-density",
            f"{len(heads)} headings for {n_words} words (one per {n_words // len(heads)} words). Short pieces rarely need this many."))


def check_format(blocks, text, n_words, rep: Report):
    bold = re.findall(r"(\*\*|__)(?=\S)(.+?)(?<=\S)\1", "\n".join(b.raw for b in blocks if b.kind != "table"))
    rep.stats["bold_spans"] = len(bold)
    if len(bold) >= 3 and n_words and len(bold) / n_words * 1000 > 4:
        rep.findings.append(Finding(MED, "format:bold", f"{len(bold)} bold spans ({len(bold) / n_words * 1000:.1f} per 1000 words). Bold scattered through prose is a chatbot habit; keep it for one or two things a skimmer must not miss."))
    label_re = re.compile(r"^(?:\*\*|__)?[^:*_\[\]\n]{1,40}(?:\*\*|__)?\s?:(?:\*\*|__)?\s")
    inline_head = [b.line for b in blocks
                   if (b.kind == "bullet" and label_re.match(b.raw))
                   or (b.kind == "para" and re.match(r"^(\*\*|__)", b.raw) and label_re.match(b.raw))]
    if len(inline_head) >= 3:
        rep.findings.append(Finding(MED, "format:label-bullets", f"{len(inline_head)} bullets or paragraphs shaped “**Label:** explanation”. Turn some into sentences or a plain list.", inline_head[0], ", ".join(map(str, inline_head[:10]))))
    bullets = [b for b in blocks if b.kind == "bullet"]
    bw = sum(len(words_in(b.text)) for b in bullets)
    if n_words >= 200 and bw / n_words > 0.4:
        rep.findings.append(Finding(LOW, "format:list-heavy", f"{bw / n_words:.0%} of the words sit in bullet lists. Unless the format calls for a list, prose usually reads better."))
    odd = {}
    for ch, name in ODD_SYMBOLS.items():
        c = text.count(ch)
        if c:
            odd[name] = odd.get(name, 0) + c
    kc = len(KEYCAP_RE.findall(text))
    if kc:
        odd["keycap number emoji"] = kc
    if odd:
        rep.findings.append(Finding(MED, "format:symbols", "Symbols people rarely type: " + ", ".join(f"{k} ×{v}" for k, v in odd.items()) + ". Use words or plain punctuation."))
    lead_emoji = [b.line for b in blocks if b.kind in ("heading", "bullet") and EMOJI_RE.match(b.raw.strip())]
    if lead_emoji:
        rep.findings.append(Finding(MED, "format:emoji-bullets", "Headings or bullets that start with an emoji.", lead_emoji[0], ", ".join(map(str, lead_emoji[:10]))))
    else:
        n_emoji = len(EMOJI_RE.findall(text))
        if n_emoji:
            rep.findings.append(Finding(LOW, "format:emoji", f"{n_emoji} emoji. Fine on social media if the voice is right; check they are ones a person would pick."))


def check_rhythm(blocks, lang, rep: Report):
    paras = [b for b in blocks if b.kind == "para"]
    sent_lens, per_para, sentences = [], [], []
    for p in paras:
        ss = split_sentences(p.text)
        sentences.extend(ss)
        if len(words_in(p.text)) >= 8:      # greetings and sign-offs don't count as paragraphs here
            per_para.append(len(ss))
        sent_lens.extend(len(words_in(s)) for s in ss if words_in(s))
    rep.sentences = len(sent_lens)
    rep.paragraphs = len(paras)
    if len(sent_lens) >= 8:
        mean = statistics.mean(sent_lens)
        sd = statistics.pstdev(sent_lens)
        cv = sd / mean if mean else 0
        short = sum(1 for n in sent_lens if n <= 7)
        long_ = sum(1 for n in sent_lens if n >= 25)
        rep.stats.update({
            "sentence_len_mean": round(mean, 1), "sentence_len_sd": round(sd, 1),
            "sentence_len_cv": round(cv, 2), "short_sentences_le7": short, "long_sentences_ge25": long_,
        })
        if cv < 0.25:
            rep.findings.append(Finding(HIGH, "rhythm:uniform-sentences", f"Sentence lengths barely vary (mean {mean:.0f} words, CV {cv:.2f}). Mix in some short sentences and let one or two run long."))
        elif cv < 0.35:
            rep.findings.append(Finding(MED, "rhythm:uniform-sentences", f"Sentence lengths vary little (mean {mean:.0f} words, CV {cv:.2f}; human prose usually lands above 0.4)."))
        if len(sent_lens) >= 12 and short == 0:
            rep.findings.append(Finding(LOW, "rhythm:no-short-sentences", "Not one sentence of seven words or fewer. A short one now and then gives the reader a beat."))
    if len(per_para) >= 4:
        rep.stats["sentences_per_paragraph"] = per_para
        mean = statistics.mean(per_para)
        cv = statistics.pstdev(per_para) / mean if mean else 0
        if len(set(per_para)) == 1 or (len(per_para) >= 6 and cv < 0.2):
            rep.findings.append(Finding(MED, "rhythm:uniform-paragraphs", f"Paragraphs all have about the same shape ({per_para} sentences). Let some be a single line and some run longer."))
    # rule of three
    conj = LIST_CONJ.get(lang, DEFAULT_CONJ)
    tri_re = re.compile(rf"{LETTERS}+(?:\s{LETTERS}+)?,\s{LETTERS}+(?:\s{LETTERS}+)?,?\s(?:{conj})\s{LETTERS}+", re.IGNORECASE)
    tri_lines = []
    for b in blocks:
        if b.kind in ("para", "bullet", "heading"):
            for _ in tri_re.finditer(b.text):
                tri_lines.append(b.line)
    rep.stats["triplets"] = len(tri_lines)
    n_words = rep.words
    if len(tri_lines) >= 3 and n_words and len(tri_lines) / n_words * 1000 > 5:
        rep.findings.append(Finding(MED, "structure:rule-of-three", f"{len(tri_lines)} lists of exactly three (“X, Y and Z”). Vary it: two items, four, or one well-chosen example.", tri_lines[0], ", ".join(map(str, tri_lines[:10]))))
    return sentences


# ---------------------------------------------------------------- main

def analyse(text: str, lang: str, extra_phrases: list[str] | None = None) -> Report:
    if lang == "auto":
        lang = detect_lang(text)
    blocks = parse_blocks(text)
    rep = Report(lang=lang)
    all_text = " ".join(b.text for b in blocks if b.kind != "table")
    rep.words = len(words_in(all_text))
    phrases = load_phrases(lang, extra_phrases)
    if not phrases:
        rep.findings.append(Finding(LOW, "setup", f"No phrase list for '{lang}'. Only language-neutral checks ran; pass --phrases FILE to add one (see references/other-languages.md)."))
    sentences = check_rhythm(blocks, lang, rep)
    check_phrases(blocks, phrases, rep.words, rep)
    check_dashes(blocks, lang, rep.words, rep)
    check_quotes(blocks, lang, rep)
    check_language_specific(blocks, lang, rep, sentences, text)
    check_headings(blocks, lang, rep.words, rep)
    check_format(blocks, text, rep.words, rep)
    rep.findings.sort(key=lambda f: (ORDER[f.level], f.line or 0))
    return rep


def render(rep: Report) -> str:
    out = [f"check_tells — lang={rep.lang} — {rep.words} words, {rep.sentences} prose sentences, {rep.paragraphs} paragraphs"]
    if rep.stats:
        keys = ["sentence_len_mean", "sentence_len_sd", "sentence_len_cv", "short_sentences_le7", "long_sentences_ge25",
                "sentences_per_paragraph", "dashes_per_1000_words", "bold_spans", "triplets", "mild_phrase_hits"]
        s = ", ".join(f"{k}={rep.stats[k]}" for k in keys if k in rep.stats)
        out.append(f"stats: {s}")
    if not rep.findings:
        out.append("\nNo flags. Still read it aloud once: the script cannot hear tone.")
        return "\n".join(out)
    counts = {lvl: sum(1 for f in rep.findings if f.level == lvl) for lvl in (HIGH, MED, LOW)}
    out.append(f"flags: {counts[HIGH]} high, {counts[MED]} medium, {counts[LOW]} low\n")
    for f in rep.findings:
        where = f" (line {f.excerpt})" if f.excerpt and f.line else (f" (line {f.line})" if f.line else "")
        ex = f"  ‹{f.excerpt}›" if f.excerpt and not f.line else ""
        out.append(f"[{f.level}] {f.kind}{where}: {f.message}{ex}")
    out.append("\nHIGH: fix. MED: fix unless there's a reason. LOW: judgment call. Don't trade one formula for another.")
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", help="text or markdown file, or - for stdin")
    ap.add_argument("--lang", default="auto", help="hr, en, de, es, fr, it, another ISO code, or auto")
    ap.add_argument("--phrases", action="append", default=[], metavar="FILE",
                    help="extra phrase list (same format as scripts/phrases/hr.txt); repeatable")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args(argv)
    text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
    rep = analyse(text, args.lang.lower(), args.phrases)
    if args.json:
        d = asdict(rep)
        print(json.dumps(d, ensure_ascii=False, indent=2))
    else:
        print(render(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
