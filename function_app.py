import azure.functions as func
import logging
import os
import json
from langchain_openai import AzureChatOpenAI, AzureOpenAIEmbeddings
from langchain_community.vectorstores import AzureSearch
from langchain_core.messages import HumanMessage, SystemMessage

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)


@app.route(route="query_rag", methods=["POST"])
def query_rag(req: func.HttpRequest) -> func.HttpResponse:
    logging.info("Processando pergunta sobre Azure Machine Learning.")

    # request
    try:
        req_body = req.get_json()
        question = req_body.get("question")
    except ValueError:
        return func.HttpResponse(
            "JSON inválido. Use: { \"question\": \"...\" }",
            status_code=400
        )

    if not question:
        return func.HttpResponse(
            "Envie uma pergunta no formato: { \"question\": \"...\" }",
            status_code=400
        )

    # embeddings
    embeddings = AzureOpenAIEmbeddings(
        azure_deployment="text-embedding-3-small",
        azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
        api_key=os.environ["AZURE_OPENAI_API_KEY"],
        openai_api_version=os.environ["AZURE_OPENAI_API_VERSION"],
    )

    # vector store
    vector_store = AzureSearch(
        azure_search_endpoint=os.environ["AZURE_SEARCH_ENDPOINT"],
        azure_search_key=os.environ["AZURE_SEARCH_KEY"],
        index_name="azureml-index",
        embedding_function=embeddings.embed_query,
        content_key="content",
        vector_search_vector_field="contentVector",
    )

    # busca vetorial direta (sem retriever, evita o bug do k duplicado)
    docs_with_scores = vector_store.similarity_search_with_relevance_scores(question, k=4)

    # monta contexto
    context = "\n\n".join([doc.page_content for doc, _ in docs_with_scores])

    # LLM
    llm = AzureChatOpenAI(
        azure_deployment="gpt-4o",
        azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
        api_key=os.environ["AZURE_OPENAI_API_KEY"],
        api_version=os.environ["AZURE_OPENAI_API_VERSION"],
    )

    # prompt e resposta
    messages = [
        SystemMessage(content=f"""Você é um assistente especialista em Azure Machine Learning.
Use APENAS o contexto abaixo para responder.
Se não houver informação suficiente, diga que não encontrou no material.

Contexto:
{context}"""),
        HumanMessage(content=question)
    ]

    answer = llm.invoke(messages).content

    # fontes
    sources = []
    for doc, score in docs_with_scores:
        sources.append({
        "chunk": doc.page_content,
        "source": doc.metadata.get("source", "desconhecido"),
        "score": round(score, 4)
    })

    # resposta final
    response = {
        "answer": answer,
        "sources": sources
    }

    return func.HttpResponse(
        body=json.dumps(response, ensure_ascii=False),
        mimetype="application/json",
        status_code=200
    )