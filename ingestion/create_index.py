from dotenv import load_dotenv
load_dotenv()

import os
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    SearchIndex,
    SearchField,
    SearchFieldDataType,
    SimpleField,
    SearchableField,
    VectorSearch,
    HnswAlgorithmConfiguration,
    VectorSearchProfile,
)
from azure.core.credentials import AzureKeyCredential


def create_index():
    client = SearchIndexClient(
        endpoint=os.environ["AZURE_SEARCH_ENDPOINT"],
        credential=AzureKeyCredential(os.environ["AZURE_SEARCH_KEY"])
    )

    fields = [
        SimpleField(
            name="id",
            type=SearchFieldDataType.String,
            key=True,
            filterable=True
        ),
        SearchableField(
            name="content",
            type=SearchFieldDataType.String,
        ),
        SimpleField(
            name="source",
            type=SearchFieldDataType.String,
            filterable=True,
            retrievable=True
        ),
        SimpleField(
            name="chunk_id",
            type=SearchFieldDataType.Int32,
            filterable=True,
            retrievable=True
        ),
        SearchField(
            name="content_vector",
            type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
            searchable=True,
            vector_search_dimensions=1536,        # text-embedding-3-small
            vector_search_profile_name="meu-perfil-hnsw"
        ),
    ]

    vector_search = VectorSearch(
        algorithms=[
            HnswAlgorithmConfiguration(name="meu-hnsw")
        ],
        profiles=[
            VectorSearchProfile(
                name="meu-perfil-hnsw",
                algorithm_configuration_name="meu-hnsw"
            )
        ]
    )

    index = SearchIndex(
        name="azureml-index",
        fields=fields,
        vector_search=vector_search
    )

    result = client.create_or_update_index(index)
    print(f"Índice '{result.name}' criado/atualizado com sucesso.")


if __name__ == "__main__":
    create_index()