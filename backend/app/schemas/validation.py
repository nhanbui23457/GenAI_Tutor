def database_text(value: str) -> str:
    """Reject strings PostgreSQL TEXT cannot store before starting a transaction."""
    if "\x00" in value:
        raise ValueError("Văn bản không được chứa ký tự NUL.")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError("Văn bản không phải UTF-8 hợp lệ.") from exc
    return value
