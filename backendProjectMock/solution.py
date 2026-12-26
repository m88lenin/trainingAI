def normalize_requirement(text: str) -> str:
    """Return a normalized local requirement string."""
    if not isinstance(text, str):
        raise TypeError('text must be a string')
    return text.strip()
