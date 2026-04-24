def chunk_text(text: str, size: int = 300) -> list[str]:
    words = text.split()
    return [
        " ".join(words[i:i + size])
        for i in range(0, len(words), size)
    ]
