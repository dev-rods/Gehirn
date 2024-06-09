
import boto3

def upload(file_name, bucket, object_name=None):
    s3_client = boto3.client('s3')
    try:
        s3_client.upload_file(file_name, bucket, object_name)
        print(f"Arquivo {file_name} carregado com sucesso no S3")
    except Exception as e:
        print(f"Erro ao fazer upload para o S3: {e}")