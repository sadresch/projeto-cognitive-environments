from dotenv import load_dotenv
load_dotenv()

import os
from ingestion.ingest import ingest_document

# pasta onde ficam seus documentos
DOCS_FOLDER = "docs"

for filename in os.listdir(DOCS_FOLDER):
    filepath = os.path.join(DOCS_FOLDER, filename)

    if filename.endswith(".txt"):
        with open(filepath, "r", encoding="utf-8") as f:
            text = f.read()
        print(f"Ingerindo: {filename}")
        result = ingest_document(text, filename)
        print(result)

    elif filename.endswith(".pdf"):
        from pypdf import PdfReader
        reader = PdfReader(filepath)
        text = "\n".join(page.extract_text() for page in reader.pages)
        print(f"Ingerindo: {filename}")
        result = ingest_document(text, filename)
        print(result)