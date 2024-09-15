import json
import os
import boto3
from datetime import datetime
from retrying import retry
region_name = os.environ.get("AWS_REGION", "us-east-1")
bedrock_agent_client = boto3.client("bedrock-agent", region_name=region_name)

def main(event, context):
    knowledge_base_id = os.environ.get("KNOWLEDGE_BASE_ID")
    bucket_name = os.environ.get("BUCKET")
    folder_prefix = os.environ.get("VIDEO_TRANSCRIPTIONS_FOLDER_PREFIX", "")
    if not knowledge_base_id:
        return {
            "statusCode": 400,
            "body": json.dumps({"message": "O parâmetro 'knowledgeBaseId' é obrigatório."})
        }
    try:
        chunking_config = configure_chunking_strategy()
        s3_config = configure_s3(bucket_name, folder_prefix)
        data_source = create_data_source(
            name=f"bedrock-gehirn-knowledge-base-{folder_prefix.replace('/', '-')}",
            description="Data source for knowledge base ingestion",
            knowledge_base_id=knowledge_base_id,
            s3_config=s3_config,
            chunking_config=chunking_config
        )
        print("Fonte de Dados criada com sucesso:", json.dumps(data_source, default=str, indent=2))
        return {
            "statusCode": 200,
            "body": json.dumps({"message": "Fonte de Dados criada com sucesso!", "dataSource": data_source}, default=str)
        }
    except Exception as e:
        print(f"Erro ao criar a Fonte de Dados: {str(e)}")
        return {
            "statusCode": 500,
            "body": json.dumps({"message": f"Erro ao criar a Fonte de Dados: {str(e)}"})
        }
def configure_chunking_strategy():
    return {
        "chunkingStrategy": "FIXED_SIZE",
        "fixedSizeChunkingConfiguration": {
            "maxTokens": 512,
            "overlapPercentage": 20
        }
    }
def configure_s3(bucket_name, folder_prefix):
    if folder_prefix:
        return {
            "bucketArn": f"arn:aws:s3:::{bucket_name}",
            "inclusionPrefixes": [folder_prefix]
        }
    else:
        return {
            "bucketArn": f"arn:aws:s3:::{bucket_name}"
        }
@retry(wait_random_min=1000, wait_random_max=2000, stop_max_attempt_number=7)
def create_data_source(name, description, knowledge_base_id, s3_config, chunking_config):
    response = bedrock_agent_client.create_data_source(
        name=name,
        description=description,
        knowledgeBaseId=knowledge_base_id,
        dataSourceConfiguration={
            "type": "S3",
            "s3Configuration": s3_config
        },
        vectorIngestionConfiguration={
            "chunkingConfiguration": chunking_config
        }
    )
    return response["dataSource"]
