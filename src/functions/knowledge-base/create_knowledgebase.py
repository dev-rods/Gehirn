import json
import os
import boto3
from retrying import retry
from datetime import datetime

region_name = os.environ.get("AWS_REGION", "us-east-1")

bedrock_agent_client = boto3.client("bedrock-agent", region_name=region_name)

def main(event, context):
    index_name = "bedrock-rag-gehirn-faiss"
    collection_arn = os.environ.get("COLLECTION_ARN")
    bucket_name = os.environ.get("BUCKET")
    embedding_model_arn = os.environ.get("EMBEDDING_MODEL_ARN")
    role_arn = os.environ.get("ROLE_ARN")
    try:
        opensearch_config = configure_opensearch(collection_arn, index_name)
        chunking_config = configure_chunking_strategy()
        s3_config = configure_s3(bucket_name)
        knowledge_base = create_knowledge_base(opensearch_config, embedding_model_arn, role_arn)        
        return {
            "statusCode": 200,
            "body": json.dumps({"message": "Base de Conhecimento criada com sucesso!", "knowledgeBase": knowledge_base}, default=str)  # Use default=str para serializar datetimes
        }
    except Exception as e:
        print(f"Erro ao criar a Base de Conhecimento: {str(e)}")
        return {
            "statusCode": 500,
            "body": json.dumps({"message": f"Erro ao criar a Base de Conhecimento: {str(e)}"})
        }

def configure_opensearch(collection_arn, index_name):
    return {
        "collectionArn": collection_arn,
        "vectorIndexName": index_name,
        "fieldMapping": {
            "vectorField": "vector",
            "textField": "text",
            "metadataField": "text-metadata"
        }
    }

def configure_chunking_strategy():
    return {
        "chunkingStrategy": "FIXED_SIZE",
        "fixedSizeChunkingConfiguration": {
            "maxTokens": 512,
            "overlapPercentage": 20
        }
    }

def configure_s3(bucket_name):
    return {
        "bucketArn": f"arn:aws:s3:::{bucket_name}"
    }

@retry(wait_random_min=1000, wait_random_max=2000, stop_max_attempt_number=7)
def create_knowledge_base(opensearch_config, embedding_model_arn, role_arn):
    response = bedrock_agent_client.create_knowledge_base(
        name=f"bedrock-gehirn-knowledge-base",
        description="Base de conhecimento Gehirn.",
        roleArn=role_arn,
        knowledgeBaseConfiguration={
            "type": "VECTOR",
            "vectorKnowledgeBaseConfiguration": {
                "embeddingModelArn": embedding_model_arn
            }
        },
        storageConfiguration={
            "type": "OPENSEARCH_SERVERLESS",
            "opensearchServerlessConfiguration": opensearch_config
        }
    )
    return json.loads(json.dumps(response["knowledgeBase"], default=str))
