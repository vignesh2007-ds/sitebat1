import re


def clean_text(text: str) -> str:
    text = re.sub(r"[ \t\u00a0]+", " ", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def chunk_text(text: str, size: int = 900, overlap: int = 150):
    chunks, cur = [], ""
    for line in text.split("\n"):
        while len(line) > size:  # split very long lines
            if cur:
                chunks.append(cur)
                cur = ""
            chunks.append(line[:size])
            line = line[size - overlap:]
        if len(cur) + len(line) + 1 > size and cur:
            chunks.append(cur)
            cur = cur[-overlap:] + "\n" + line
        else:
            cur = f"{cur}\n{line}" if cur else line
    if cur.strip():
        chunks.append(cur)
    return chunks
