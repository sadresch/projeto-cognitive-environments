# RAG com Azure AI Services — Manual Técnico de Azure ML

Aplicação de **Retrieval-Augmented Generation (RAG)** desenvolvida como trabalho final da disciplina de Serviços Cognitivos em Cloud. A aplicação responde perguntas sobre Azure Machine Learning com base em um manual técnico indexado no Azure AI Search, utilizando GPT-4o para geração de respostas.

---

## Visão Geral

O usuário envia uma pergunta via HTTP POST. A aplicação busca os trechos mais relevantes do manual técnico usando busca vetorial e utiliza o GPT-4o para gerar uma resposta contextualizada, retornando também as fontes utilizadas.

**Domínio de conhecimento:** Manual Técnico de Azure Machine Learning (20 capítulos cobrindo Workspace, Pipelines, MLOps, Responsible AI, entre outros).

---

## Arquitetura

```
┌───────────┐   POST /api/query_rag   ┌──────────────────────────┐
│  Cliente  │ ──────────────────────▶ │     Azure Function        │
│ (Postman) │ ◀────────────────────── │   func-cognitive-rag      │
└───────────┘   answer + sources      └────────┬─────────────────┘
                                               │
                          ┌────────────────────┼──────────────────┐
                          ▼                    ▼                   ▼
                 ┌──────────────┐   ┌──────────────────┐   ┌────────────┐
                 │ Azure OpenAI │   │  Azure AI Search  │   │  Ingestão  │
                 │   GPT-4o     │   │  azureml-index    │   │  chunker   │
                 │ embeddings   │   │  busca vetorial   │   │  + embed.  │
                 └──────────────┘   └──────────────────┘   └────────────┘
```

### Fluxo de consulta
1. Cliente envia `{ "question": "..." }` via POST
2. Azure Function gera o embedding da pergunta
3. Busca vetorial retorna os 4 chunks mais relevantes do índice
4. GPT-4o gera a resposta usando os chunks como contexto
5. API retorna `answer` + `sources` (chunk, arquivo, chunk_id)

### Fluxo de ingestão
1. Documento `.txt` é carregado da pasta `docs/`
2. Texto é dividido em chunks de 1000 caracteres com overlap de 200
3. Embeddings gerados com `text-embedding-3-small`
4. Chunks e vetores persistidos no Azure AI Search

---

## Estrutura do Projeto

```
projeto_cognitive_environments/
├── docs/
│   └── azure_ml.txt          # Base documental
├── ingestion/
│   ├── __init__.py
│   ├── chunker.py            # Estratégia de chunking
│   ├── create_index.py       # Criação do índice vetorial
│   └── ingest.py             # Pipeline de ingestão
├── function_app.py           # Azure Function (endpoint RAG)
├── host.json
├── requirements.txt
├── local.settings.json       # Variáveis de ambiente (não commitado)
└── test_ingest.py            # Script de teste de ingestão
```

---

## Pré-requisitos

- Python 3.11+
- [Azure Functions Core Tools v4](https://learn.microsoft.com/pt-br/azure/azure-functions/functions-run-local)
- [Azure CLI](https://learn.microsoft.com/pt-br/cli/azure/install-azure-cli)
- Conta Azure com os seguintes recursos provisionados:
  - Azure OpenAI (deployments: `gpt-4o` e `text-embedding-3-small`)
  - Azure AI Search

---

## Variáveis de Ambiente

Crie o arquivo `local.settings.json` na raiz do projeto:

```json
{
  "IsEncrypted": false,
  "Values": {
    "AzureWebJobsStorage": "",
    "FUNCTIONS_WORKER_RUNTIME": "python",
    "AZURE_OPENAI_ENDPOINT": "https://<seu-recurso>.openai.azure.com/",
    "AZURE_OPENAI_API_KEY": "<sua-chave>",
    "AZURE_OPENAI_API_VERSION": "2024-02-01",
    "AZURE_SEARCH_ENDPOINT": "https://<seu-recurso>.search.windows.net",
    "AZURE_SEARCH_KEY": "<sua-chave>"
  }
}
```

> ⚠️ Nunca commite este arquivo. Ele já está no `.gitignore`.

---

## Como Executar Localmente

```bash
# 1. Clone o repositório e entre na pasta
git clone <url-do-repositorio>
cd projeto_cognitive_environments

# 2. Crie e ative o ambiente virtual
python -m venv .venv
.venv\Scripts\Activate.ps1   # Windows
# source .venv/bin/activate  # Linux/Mac

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Crie o índice no Azure AI Search
python -m ingestion.create_index

# 5. Ingira os documentos
python test_ingest.py

# 6. Suba a função localmente
func start
```

A API estará disponível em: `http://localhost:7071/api/query_rag`

---

## Como Fazer o Deploy

```bash
# 1. Login no Azure
az login

# 2. Crie a Storage Account (necessária para a Function App)
az storage account create \
  --name stcognitiverag \
  --resource-group cognite_environments \
  --location eastus \
  --sku Standard_LRS

# 3. Crie a Function App
az functionapp create \
  --resource-group cognite_environments \
  --consumption-plan-location eastus \
  --runtime python \
  --runtime-version 3.11 \
  --functions-version 4 \
  --name func-cognitive-rag \
  --storage-account stcognitiverag \
  --os-type linux

# 4. Configure as variáveis de ambiente
az functionapp config appsettings set \
  --name func-cognitive-rag \
  --resource-group cognite_environments \
  --settings \
    AZURE_OPENAI_ENDPOINT="<valor>" \
    AZURE_OPENAI_API_KEY="<valor>" \
    AZURE_OPENAI_API_VERSION="2024-02-01" \
    AZURE_SEARCH_ENDPOINT="<valor>" \
    AZURE_SEARCH_KEY="<valor>"

# 5. Publique a função
func azure functionapp publish func-cognitive-rag
```

URL em produção: `https://func-cognitive-rag.azurewebsites.net/api/query_rag`

---

## Exemplos de Uso

### Exemplo 1 — Compute Cluster

**Request:**
```bash
curl -X POST https://func-cognitive-rag.azurewebsites.net/api/query_rag \
  -H "Content-Type: application/json" \
  -d '{"question": "O que é um Compute Cluster?"}'
```

**Response:**
```json
{
  "answer": "Um Compute Cluster no Azure Machine Learning é um recurso que permite escalabilidade automática para o treinamento de modelos em larga escala...",
  "sources": [
    {
      "chunk": "Compute Clusters permitem escalabilidade automática para treinamento de modelos em larga escala...",
      "source": "azure_ml.txt",
      "score": 0.6253
    }
  ]
}
```

### Exemplo 2 — MLOps

**Request:**
```json
{ "question": "O que é MLOps?" }
```

**Response:**
```json
{
  "answer": "MLOps combina práticas de Machine Learning e DevOps para automatizar o desenvolvimento, testes, implantação e monitoramento de modelos...",
  "sources": [...]
}
```

### Exemplo 3 — Casos de uso

**Request:**
```json
{ "question": "Quais são os casos de uso do Azure ML?" }
```

**Response:**
```json
{
  "answer": "O Azure ML é utilizado em diversos cenários, como previsão de demanda, detecção de fraudes, classificação de documentos, recomendação de produtos e manutenção preditiva...",
  "sources": [...]
}
```

---

## Decisões Técnicas

### Estratégia de chunking
Chunking fixo com tamanho de 1000 caracteres e overlap de 200 caracteres. O overlap garante que o contexto entre chunks adjacentes não seja perdido, evitando respostas incompletas quando uma informação está na fronteira entre dois chunks.

### Banco vetorial
**Azure AI Search** foi utilizado por ser o banco vetorial nativo do ecossistema Azure, com integração direta ao Azure OpenAI e suporte a busca híbrida (vetorial + full-text). O índice foi configurado com o algoritmo HNSW para busca vetorial aproximada eficiente.

### Modelo de embeddings
`text-embedding-3-small` da OpenAI, com 1536 dimensões. Oferece boa relação custo-benefício para embeddings de documentos técnicos em português e inglês.

### Modelo de geração
`GPT-4o` para geração das respostas. Escolhido pela capacidade de seguir instruções precisas (usar apenas o contexto fornecido) e qualidade de resposta em português.

### Framework de deploy
**Azure Functions** com plano de consumo (serverless), eliminando custos quando a API não está sendo utilizada e permitindo escalabilidade automática.

---
## Vídeo de Demonstração

[Link do vídeo](https://drive.google.com/file/d/1k57Ij9DKkwJJwJgeG4dHi0-afSyitI-o/view?usp=sharing)

> O vídeo demonstra 3 consultas à API deployada com a URL em nuvem visível.

## Infrastructure as Code (Bônus)

Os templates na pasta `infra/` provisionam automaticamente toda a infraestrutura necessária usando **Bicep**.

```bash
cd infra
./deploy.sh
```