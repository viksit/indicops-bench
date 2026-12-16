"""Unicode policy for the Hindi content fields. Numbers are not lexical words."""

import re
import unicodedata as ud

LETTER = re.compile(r"[\u0904-\u0939\u0958-\u0961\u0972-\u097F]")
DIGITS = "०१२३४५६७८९"
ASCII = "0123456789"


def nfc(text):
    return ud.normalize("NFC", text)


def normalized(text):
    return " ".join(nfc(text).casefold().split())


def fold_digits(text):
    return nfc(text).translate(str.maketrans(DIGITS, ASCII))


def has_devanagari(text):
    return bool(LETTER.search(nfc(text)))


def has_latin_leak(text):
    return any(
        c.isalpha() and "LATIN" in ud.name(c, "") for c in ud.normalize("NFKC", text)
    )


def word_char(c):
    return c.isalnum() or ud.category(c).startswith("M") or c == "_"


def whole_word(text, word):
    text, word = nfc(text), nfc(word)
    if not word:
        return False
    for match in re.finditer(re.escape(word), text):
        i, j = match.span()
        if (not i or not word_char(text[i - 1])) and (
            j == len(text) or not word_char(text[j])
        ):
            return True
    return False


def lexical_words(text):
    """Keep marks with their base and do not split an alphanumeric token into words."""
    buf = []
    for c in nfc(text) + " ":
        if word_char(c):
            buf.append(c)
        elif buf:
            token = "".join(buf)
            if has_devanagari(token):
                yield token
            buf.clear()


def count_words(text):
    return sum(1 for _ in lexical_words(text))


def valid_script(text):
    attached = False
    for c in nfc(text):
        if LETTER.fullmatch(c):
            attached = True
        elif attached and "\u0900" <= c <= "\u097f" and ud.category(c).startswith("M"):
            continue
        elif c.isspace() or c in DIGITS + ASCII + "₹" or ud.category(c).startswith("P"):
            attached = False
        else:
            return False
    return has_devanagari(text)
