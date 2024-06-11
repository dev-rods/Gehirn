import boto3
import os

def upload(file_name, bucket, object_name=None):
    s3_client = boto3.client('s3')
    try:
        s3_client.upload_file(file_name, bucket, object_name)
        print(f"Arquivo {file_name} carregado com sucesso no S3")
    except Exception as e:
        print(f"Erro ao fazer upload para o S3: {e}")

import boto3
import os

def upload(file_name, bucket, object_name=None):
    s3_client = boto3.client('s3')
    try:
        s3_client.upload_file(file_name, bucket, object_name)
        print(f"Arquivo {file_name} carregado com sucesso no S3")
    except Exception as e:
        print(f"Erro ao fazer upload para o S3: {e}")

def download_files_with_prefix(bucket_name, folder, prefix, download_path):
    s3_client = boto3.client('s3')
    full_prefix = f"{folder}/{prefix}"
    try:
        response = s3_client.list_objects_v2(Bucket=bucket_name, Prefix=full_prefix)
        print(response)
        if 'Contents' not in response:
            print(f"Nenhum objeto encontrado com o prefixo {full_prefix} no bucket {bucket_name}.")
            return
        for obj in response['Contents']:
            key = obj['Key']
            file_name = os.path.join(download_path, os.path.basename(key))
            s3_client.download_file(bucket_name, key, file_name)
            print(f"Arquivo {key} baixado com sucesso para {file_name}")
    except Exception as e:
        print(f"Erro ao baixar arquivos do S3: {e}")



