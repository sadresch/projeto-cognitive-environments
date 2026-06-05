from dotenv import load_dotenv
load_dotenv()

import os
import uuid
from azure.search.documents import SearchClient
from azure.core.credentials import AzureKeyCredential
from langchain_openai import AzureOpenAIEmbeddings
from ingestion.chunker import chunk_text


def ingest_document(text: str, filename: str):

    embeddings = AzureOpenAIEmbeddings(
        azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
        api_key=os.environ["AZURE_OPENAI_API_KEY"],
        api_version=os.environ["AZURE_OPENAI_API_VERSION"],
        azure_deployment="text-embedding-3-small"
    )

    search_client = SearchClient(
        endpoint=os.environ["AZURE_SEARCH_ENDPOINT"],
        index_name="azureml-index",
        credential=AzureKeyCredential(os.environ["AZURE_SEARCH_KEY"])
    )

    chunks = chunk_text(text)

    documents = []

    for i, chunk in enumerate(chunks):

        vector = embeddings.embed_query(chunk)

        documents.append({
            "id": str(uuid.uuid4()),
            "content": chunk,
            "content_vector": vector,
            "source": filename,
            "chunk_id": i
        })

    search_client.upload_documents(documents)

    return {
        "message": "Ingestão concluída com sucesso",
        "chunks_created": len(documents)
    }