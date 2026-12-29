from backend.transcription.word_numbering import number_words, quote, split_words


def test_words_are_numbered_in_order():
    assert number_words(split_words("Dolo 650  din\nmein")) == "[0]Dolo [1]650 [2]din [3]mein"


def test_quote_returns_the_exact_words():
    words = split_words("Dolo 650 din mein do baar")
    assert quote(words, [0, 1]) == "Dolo 650"


def test_quote_rejects_bad_positions():
    words = ["Dolo", "650"]
    for at in ([], [0], [1, 0], [0, 2], [-1, 1]):
        assert quote(words, at) is None
