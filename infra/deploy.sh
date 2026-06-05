#!/bin/bash
# Script de deploy da infraestrutura via Bicep
# Uso: ./infra/deploy.sh

set -e

RESOURCE_GROUP="cognite_environments"
LOCATION="eastus"
PREFIX="cognitive"

echo "==> Fazendo login no Azure..."
az login

echo "==> Criando Resource Group (se não existir)..."
az group create \
  --name $RESOURCE_GROUP \
  --location $LOCATION

echo "==> Informe as variáveis sensíveis:"
read -p "AZURE_OPENAI_ENDPOINT: " OPENAI_ENDPOINT
read -p "AZURE_OPENAI_API_KEY: " OPENAI_KEY
read -p "AZURE_SEARCH_ENDPOINT: " SEARCH_ENDPOINT
read -p "AZURE_SEARCH_KEY: " SEARCH_KEY

echo "==> Provisionando infraestrutura com Bicep..."
az deployment group create \
  --resource-group $RESOURCE_GROUP \
  --template-file main.bicep \
  --parameters \
    location=$LOCATION \
    prefix=$PREFIX \
    openAiEndpoint=$OPENAI_ENDPOINT \
    openAiApiKey=$OPENAI_KEY \
    searchEndpoint=$SEARCH_ENDPOINT \
    searchApiKey=$SEARCH_KEY

echo "==> Infraestrutura provisionada com sucesso!"
echo "==> Publicando Azure Function..."

FUNCTION_NAME=$(az deployment group show \
  --resource-group $RESOURCE_GROUP \
  --name main \
  --query properties.outputs.functionAppName.value \
  --output tsv)

func azure functionapp publish $FUNCTION_NAME

echo ""
echo "✅ Deploy concluído!"
echo "URL da API:"
az deployment group show \
  --resource-group $RESOURCE_GROUP \
  --name main \
  --query properties.outputs.functionAppUrl.value \
  --output tsv
