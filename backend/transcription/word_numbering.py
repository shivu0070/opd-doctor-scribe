"""Numbers the words of a transcript and rebuilds quotes from positions."""


def split_words(text: str) -> list[str]:
    return text.split()


def number_words(words: list[str]) -> str:
    return " ".join(f"[{i}]{word}" for i, word in enumerate(words))


def quote(words: list[str], at: list[int]) -> str | None:
    """The exact words at [first, last], or None if the positions are invalid."""
    if len(at) != 2:
        return None
    first, last = at
    if not 0 <= first <= last < len(words):
        return None
    return " ".join(words[first : last + 1])
