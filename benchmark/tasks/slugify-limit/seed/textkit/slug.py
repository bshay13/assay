"""URL slug helpers."""

import re
import unicodedata


def slugify(text):
    """Convert text to a lowercase ASCII, hyphen-separated slug.

    Accents are folded to their base letters; any run of non-alphanumeric
    characters becomes a single hyphen; leading/trailing hyphens are removed.
    """
    folded = unicodedata.normalize("NFKD", text)
    ascii_text = folded.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
