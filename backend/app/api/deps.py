from fastapi import Query


def get_locale(locale: str = Query("fr", pattern="^(fr|ar)$")) -> str:
    """Resolve the request locale (defaults to French, the primary user language)."""
    return locale
