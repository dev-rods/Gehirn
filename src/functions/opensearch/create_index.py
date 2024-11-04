import json
import os
import time
import boto3
from opensearchpy import OpenSearch, RequestsHttpConnection, AWSV4SignerAuth

host = os.environ.get("OPENSEARCH_HOST")
region_name = os.environ.get("AWS_REGION", "us-east-1")

def main(event, context):
    index_name = "bedrock-rag-gehirn-faiss"
    try:
        response = create_opensearch_index(index_name)
        return { "statusCode": 200, "body": json.dumps({"message": "Índice criado com sucesso!", "response": response}) }
    except Exception as e:
        print(f"Erro ao criar o índice: {str(e)}")
        return { "statusCode": 500, "body": json.dumps({"message": f"Erro ao criar o índice: {str(e)}"}) }

# def create_opensearch_index(index_name):
#     boto3_session = boto3.Session(region_name=region_name)
#     credentials = boto3_session.get_credentials()
#     awsauth = AWSV4SignerAuth(credentials, region_name, "aoss")    
#     body_json = {
#         "settings": {
#             "index.knn": "true"  # Ativa KNN no índice
#         },
#         "mappings": {
#             "properties": {
#                 "vector": {
#                     "type": "knn_vector",
#                     "dimension": 1536,  # Ajuste a dimensão para corresponder ao seu modelo de embeddings
#                     "method": {  # Configura o método para FAISS com HNSW
#                         "engine": "faiss",
#                         "name": "hnsw"
#                     }
#                 },
#                 "text": {
#                     "type": "text"
#                 },
#                 "text-metadata": {
#                     "type": "text"
#                 }
#             }
#         }
#     }
#     oss_client = OpenSearch(
#         hosts=[{"host": host, "port": 443}],
#         http_auth=awsauth,
#         use_ssl=True,
#         verify_certs=True,
#         connection_class=RequestsHttpConnection,
#         timeout=300
#     )
#     time.sleep(60)
#     response = oss_client.indices.create(index=index_name, body=json.dumps(body_json))
#     print(f"Índice {index_name} criado com sucesso.")
#     return response

def create_opensearch_index(index_name):
    boto3_session = boto3.Session(region_name=region_name)
    credentials = boto3_session.get_credentials()
    awsauth = AWSV4SignerAuth(credentials, region_name, "es")  # Ajuste para "es" ao invés de "aoss" para instância gerenciada
    
    # Configuração do índice com KNN
    body_json = {
        "settings": {
            "index.knn": "true"  # Ativa KNN no índice
        },
        "mappings": {
            "properties": {
                "vector": {
                    "type": "knn_vector",
                    "dimension": 1536,  # Dimensão do seu modelo de embeddings
                    "method": {  # Configura o método para FAISS com HNSW
                        "engine": "faiss",
                        "name": "hnsw"
                    }
                },
                "text": {
                    "type": "text"
                },
                "text-metadata": {
                    "type": "text"
                }
            }
        }
    }
    
    oss_client = OpenSearch(
        hosts=[{"host": host, "port": 443}],
        http_auth=awsauth,
        use_ssl=True,
        verify_certs=True,
        connection_class=RequestsHttpConnection,
        timeout=300
    )
    
    # Aguarde um momento para garantir que a conexão esteja pronta, se necessário
    time.sleep(10)
    response = oss_client.indices.create(index=index_name, body=json.dumps(body_json))
    print(f"Índice {index_name} criado com sucesso.")
    return response