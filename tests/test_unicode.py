import pytest

from indicops_bench.normalization import (
    count_words,
    has_devanagari,
    has_latin_leak,
    nfc,
    valid_script,
    whole_word,
)


@pytest.mark.parametrize("bad", ["१", "।", "!!", "-", "़", "०१२", "॥", "123", ""])
def test_no_base_letter(bad):
    assert not has_devanagari(bad)
    assert not valid_script(bad)
    assert not count_words(bad)


@pytest.mark.parametrize("leak", ["A", "A B C", "U.P.I.", "A1B2", "é", "ñ", "Ł", "Ｘ"])
def test_latin(leak):
    assert has_latin_leak(leak)
    assert not valid_script("कक्षा में " + leak)


def test_boundaries():
    assert nfc("पढ़ना") == nfc("पढ़ना")
    assert whole_word("आज पढ़ना।", "पढ़ना")
    assert not whole_word("पढना", "पढ़ना")
    assert not whole_word("विशेषज्ञ", "विशेष")
    assert not whole_word("बचाव", "बचा")
    assert not whole_word("पानी", "पान")
    assert whole_word("।विशेष!", "विशेष")
    assert not whole_word("अविशेष", "विशेष")


def test_marks():
    assert valid_script("पढ़ना चाहिए। 12 १२")
    assert count_words("- पढ़ना ! चाहिए । १२ 3") == 2
    assert not valid_script("़शब्द सही")
    assert not valid_script("एक १ा दो")
