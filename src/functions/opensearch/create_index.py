import json
import os
import time
import boto3
from opensearchpy import OpenSearch, RequestsHttpConnection, AWSV4SignerAuth

collection_id = os.environ.get("OPENSEARCH_COLLECTION_ID")
region_name = os.environ.get("AWS_REGION", "us-east-1")

def main(event, context):
    index_name = "bedrock-rag-gehirn"
    try:
        response = create_opensearch_index(collection_id, index_name)
        return {
            "statusCode": 200,
            "body": json.dumps({"message": "Índice criado com sucesso!", "response": response})
        }
    except Exception as e:
        print(f"Erro ao criar o índice: {str(e)}")
        return {
            "statusCode": 500,
            "body": json.dumps({"message": f"Erro ao criar o índice: {str(e)}"})
        }

def create_opensearch_index(collection_id, index_name, suffix):
    boto3_session = boto3.Session(region_name=region_name)
    credentials = boto3_session.get_credentials()
    awsauth = AWSV4SignerAuth(credentials, region_name, "aoss")
    host = f"{collection_id}.{region_name}.aoss.amazonaws.com"
    body_json = {
        "settings": {
            "index.knn": "true"
        },
        "mappings": {
            "properties": {
                "vector": {
                    "type": "knn_vector",
                    "dimension": 1536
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
    time.sleep(60)
    response = oss_client.indices.create(index=index_name, body=json.dumps(body_json))
    print(f"Índice {index_name} criado com sucesso.")
    return response
