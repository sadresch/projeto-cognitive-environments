def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200):
    """
    Divide um texto em chunks menores com overlap.
    Isso ajuda o modelo a não perder contexto no RAG.
    """

    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)

        start = end - overlap

    return chunks