"""Text helpers shared by the collectors."""


def shorten(text, limit):
    """Cut `text` to at most `limit` characters without splitting a word.

    A shortened text always ends with "…" so the reader can see it was cut.
    """
    if len(text) <= limit:
        return text
    cut = text[: limit - 1]  # keep one character for the "…"
    if not text[limit - 1].isspace():
        # The cut falls inside a word: drop that partial word.
        head, space, _ = cut.rpartition(" ")
        if space:
            cut = head
    return cut.rstrip(" ,;:.-–—(«") + "…"
