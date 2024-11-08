import json
import os
import boto3
from time import sleep

region_name = os.environ.get("AWS_REGION", "us-east-1")
bedrock_agent_client = boto3.client("bedrock-agent", region_name=region_name)

def main(event, context):
    knowledge_base_id = os.environ.get("KNOWLEDGE_BASE_ID")
    data_source_id = os.environ.get("DATA_SOURCE_ID")
    # data_source_id = os.environ.get("DATA_SOURCE_VIDEO_TRANSCRIPTIONS_ID")
    if not knowledge_base_id or not data_source_id:
        return {
            "statusCode": 400,
            "body": json.dumps({"message": "Os parâmetros 'knowledgeBaseId' e 'dataSourceId' são obrigatórios."})
        }
    print(f"Knowledge Base ID: {knowledge_base_id}")
    print(f"Data Source ID: {data_source_id}")
    try:
        ingestion_job = start_ingestion_job(knowledge_base_id, data_source_id)
        print("Job de Ingestão Iniciado:", json.dumps(ingestion_job, default=str, indent=2))
        final_job_status = monitor_ingestion_job(knowledge_base_id, data_source_id, ingestion_job["ingestionJobId"])
        print("Status Final do Job de Ingestão:", json.dumps(final_job_status, default=str, indent=2))
        return {
            "statusCode": 200,
            "body": json.dumps({"message": "Job de Ingestão concluído com sucesso!", "jobStatus": final_job_status}, default=str)
        }
    except Exception as e:
        print(f"Erro ao iniciar o Job de Ingestão: {str(e)}")
        return {
            "statusCode": 500,
            "body": json.dumps({"message": f"Erro ao iniciar o Job de Ingestão: {str(e)}"})
        }

def start_ingestion_job(knowledge_base_id, data_source_id):
    response = bedrock_agent_client.start_ingestion_job(
        knowledgeBaseId=knowledge_base_id,
        dataSourceId=data_source_id
    )
    return response["ingestionJob"]

def monitor_ingestion_job(knowledge_base_id, data_source_id, ingestion_job_id):
    while True:
        get_job_response = bedrock_agent_client.get_ingestion_job(
            knowledgeBaseId=knowledge_base_id,
            dataSourceId=data_source_id,
            ingestionJobId=ingestion_job_id
        )
        job = get_job_response["ingestionJob"]
        print(f"Status do Job de Ingestão: {job['status']}")
        if job["status"] == "COMPLETE" or job["status"] == "FAILED":
            return job