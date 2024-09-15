import json
import boto3
import os
import time
from src.utils.s3 import upload

s3_client = boto3.client("s3")
transcribe_client = boto3.client("transcribe")

input_bucket = os.environ.get("BASE_S3_BUCKET_NAME") + "videos"
output_bucket = os.environ.get("BASE_S3_BUCKET_NAME") + "extractions"
output_folder = "video_transcriptions"

def main(event, context):
    tmp_dir = "/tmp"
    if not os.path.exists(tmp_dir):
        os.makedirs(tmp_dir)
    videos_to_transcribe = get_videos_from_s3(input_bucket)
    print(f"Vídeos a serem transcritos: {videos_to_transcribe}")
    for video in videos_to_transcribe:
        job_name = start_transcription_job(video, input_bucket, output_bucket)
        check_transcription_job_status(job_name)
    return {
        "statusCode": 200,
        "body": json.dumps("Processo de transcrição concluído com sucesso!")
    }

def get_videos_from_s3(bucket_name):
    response = s3_client.list_objects_v2(Bucket=bucket_name)
    if "Contents" not in response:
        print(f"Nenhum arquivo encontrado no bucket {bucket_name}.")
        return []
    videos = [content["Key"] for content in response["Contents"] if content["Key"].endswith(".mp4")]
    return videos

def start_transcription_job(file_name, input_bucket, output_bucket):
    job_name = f"transcription-job-{int(time.time())}"
    media_uri = f"s3://{input_bucket}/{file_name}"
    output_key = f"{output_folder}/{os.path.splitext(file_name)[0]}.json"
    response = transcribe_client.start_transcription_job(
        TranscriptionJobName=job_name,
        Media={"MediaFileUri": media_uri},
        MediaFormat="mp4",
        LanguageCode="pt-BR",
        OutputBucketName=output_bucket,
        OutputKey=output_key
    )
    print(f"Tarefa de transcrição '{job_name}' iniciada para o arquivo '{file_name}'.")
    return job_name

def check_transcription_job_status(job_name):
    while True:
        status = transcribe_client.get_transcription_job(TranscriptionJobName=job_name)
        job_status = status["TranscriptionJob"]["TranscriptionJobStatus"]
        if job_status in ["COMPLETED", "FAILED"]:
            print(f"Tarefa de transcrição '{job_name}' {job_status}.")
            break
        print(f"Tarefa de transcrição '{job_name}' em andamento... Aguardando conclusão.")
        time.sleep(30)

def upload_file_to_s3(file_path, bucket_name, s3_key):
    s3_client.upload_file(file_path, bucket_name, s3_key)
    print(f"Arquivo '{file_path}' enviado para o bucket S3 '{bucket_name}' como '{s3_key}'.")
