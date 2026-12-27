"""Secret references.

Only references are stored in the database, logs and exports. Values
are resolved backend-side from the environment as
``LLMBENCHKIT_SECRET_<reference>``. (macOS Keychain resolution is a
later enhancement; the reference-only contract is the same.)
"""

import os


def resolve_secret_ref(reference: str | None) -> str | None:
    """Return the secret value for a reference, or None when unset."""
    if not reference:
        return None
    value = os.environ.get(f"LLMBENCHKIT_SECRET_{reference}")
    return value or None
