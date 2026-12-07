"""URL slug helpers."""

import re
import unicodedata


def slugify(text, max_len=None):
    """Convert text to a lowercase ASCII, hyphen-separated slug.

    Accents are folded to their base letters; any run of non-alphanumeric
    characters becomes a single hyphen; leading/trailing hyphens are removed.

    If max_len is given, the slug is at most max_len characters, cut at a word
    boundary where possible (never leaving a trailing hyphen). A first word
    longer than max_len is hard-cut. max_len <= 0 raises ValueError.
    """
    if max_len is not None and max_len <= 0:
        raise ValueError("max_len must be positive")
    folded = unicodedata.normalize("NFKD", text)
    ascii_text = folded.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
    if max_len is None or len(slug) <= max_len:
        return slug
    if slug[max_len] == "-":
        return slug[:max_len]
    cut = slug.rfind("-", 0, max_len)
    if cut > 0:
        return slug[:cut]
    return slug[:max_len].rstrip("-")
