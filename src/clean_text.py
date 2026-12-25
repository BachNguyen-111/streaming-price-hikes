"""Text cleaning and simple text flags for reviews.

Everything here is rule-based, so each decision can be explained and rechecked:
- clean():          one line of tidy text; keeps the wording, case and prices.
- is_english():     False only when there is clear evidence of another language.
                    Short or ambiguous texts ("Good", "Netflix") count as English.
- mentions_money(): matches a broad money keyword list. It is used to stratify the
                    label sample and is NOT the price-complaint label.
"""

import html
import re
import unicodedata

QUOTES = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u00a0": " "})

# Deliberately broad: a match does not mean the review complains about price.
MONEY_RE = re.compile(
    r"\$|\bpric|\bexpensive|\bcost|\bdollar|\bafford|\bcheap|\bmoney|\bpay|\bcharg|"
    r"\bsubscri|\bfee\b|\bfees\b|\braise|\bincreas|\bhike|\bbill",
    re.IGNORECASE,
)

ENGLISH = frozenset(
    "the and is it to of this that i you my for but not have with was are on be so can when just they "
    "all get what your like if there or an as we do don't it's i'm very good great love app please why "
    "would will how more has watch time because from only now bad best movies shows".split()
)
# Common words of Spanish, Portuguese, French, German and Italian that are not also English words.
OTHER = frozenset(
    "que de la el los las en es una por para con muy pero porque como mi se lo del esta está todo más mas "
    "buena bueno excelente mejor gracias películas peliculas puedo tiene hay sin cuando aplicación aplicacion "
    "não nao uma muito você voce filmes isso meu em um os "
    "le les des est et pas je une pour avec très tres sur vous c'est "
    "der und ist nicht ich ein eine mit auf sehr zu das "
    "il che di sono non è molto".split()
)
WORD_RE = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)?")


def clean(text: str | None) -> str:
    # NFKC also turns decorative letters (such as mathematical script) into plain ones.
    text = unicodedata.normalize("NFKC", html.unescape(text or "")).translate(QUOTES)
    return re.sub(r"\s+", " ", text).strip()


def full_text(title: str | None, body: str | None) -> str:
    title, body = clean(title), clean(body)
    return f"{title}. {body}" if title and body else title or body


def is_english(text: str) -> bool:
    letters = [c for c in text if c.isalpha()]
    if letters and sum(ord(c) > 0x24F for c in letters) > len(letters) / 2:
        return False  # mostly a non-Latin script such as Arabic, Cyrillic or Chinese
    words = WORD_RE.findall(text.lower())
    other = sum(w in OTHER for w in words)
    return not (other >= 2 and other > sum(w in ENGLISH for w in words))


def mentions_money(text: str) -> bool:
    return MONEY_RE.search(text) is not None
