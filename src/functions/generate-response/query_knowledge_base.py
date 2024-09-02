import json
import os
import boto3

region_name = os.environ.get("AWS_REGION", "us-east-1")
bedrock_agent_runtime_client = boto3.client("bedrock-agent-runtime", region_name=region_name)

def main(event, context):
    query = "Quais os pontos essenciais a serem observados no gestor de pedidos?"
    knowledge_base_id = os.environ.get("KNOWLEDGE_BASE_ID")
    model_arn = os.environ.get("EMBEDDING_MODEL_ARN")
    bedrock_client = boto3.client("bedrock", region_name=region_name)
    response = bedrock_client.list_foundation_models()
    print(response)
    if not query or not knowledge_base_id or not model_arn:
        return {
            "statusCode": 400,
            "body": json.dumps({"message": "Os parâmetros 'query', 'knowledgeBaseId' e 'modelArn' são obrigatórios."})
        }

    print(f"Query: {query}")
    print(f"Knowledge Base ID: {knowledge_base_id}")
    print(f"Model ARN: {model_arn}")

    try:
        # Chama a API RetrieveAndGenerate
        generated_text, contexts = retrieve_and_generate(query, knowledge_base_id, model_arn)
        print("Texto gerado:", generated_text)
        print("Contextos recuperados:", contexts)
        
        # Chama a API Retrieve
        relevant_documents = retrieve_relevant_documents(query, knowledge_base_id)
        print("Documentos relevantes recuperados:", relevant_documents)

        return {
            "statusCode": 200,
            "body": json.dumps({
                "generatedText": generated_text,
                "contexts": contexts,
                "relevantDocuments": relevant_documents
            })
        }
    except Exception as e:
        print(f"Erro ao realizar a consulta na Base de Conhecimento: {str(e)}")
        return {
            "statusCode": 500,
            "body": json.dumps({"message": f"Erro ao realizar a consulta na Base de Conhecimento: {str(e)}"})
        }

def retrieve_and_generate(query, knowledge_base_id, model_arn):
    response = bedrock_agent_runtime_client.retrieve_and_generate(
        input={
            "text": query
        },
        retrieveAndGenerateConfiguration={
            "type": "KNOWLEDGE_BASE",
            "knowledgeBaseConfiguration": {
                "knowledgeBaseId": knowledge_base_id,
                "modelArn": model_arn
            }
        }
    )

    generated_text = response["output"]["text"]

    # Extrai os contextos recuperados
    citations = response["citations"]
    contexts = []
    for citation in citations:
        retrievedReferences = citation["retrievedReferences"]
        for reference in retrievedReferences:
            contexts.append(reference["content"]["text"])

    return generated_text, contexts

def retrieve_relevant_documents(query, knowledge_base_id):
    response = bedrock_agent_runtime_client.retrieve(
        retrievalQuery={
            "text": query
        },
        knowledgeBaseId=knowledge_base_id,
        retrievalConfiguration={
            "vectorSearchConfiguration": {
                "numberOfResults": 3  # Recupera os 3 documentos mais relevantes
            }
        }
    )

    return response["retrievalResults"]
