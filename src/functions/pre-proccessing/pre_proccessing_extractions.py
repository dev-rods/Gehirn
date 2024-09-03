import json
import pandas as pd
import boto3
import os
from bs4 import BeautifulSoup
from urllib.parse import urlparse
s3 = boto3.client('s3')

def main(event, context):
    bucket = os.environ.get('BASE_S3_BUCKET_NAME') + 'extractions'
    input_folder = os.environ.get('DB_EXTRACTIONS_S3_FOLDER')
    output_folder = os.environ.get('DB_PROCESSED_S3_FOLDER')
    response = s3.list_objects_v2(Bucket=bucket, Prefix=input_folder)
    if 'Contents' not in response:
        return {'statusCode': 404, 'body': json.dumps('No files found for processing.')}
    for obj in response['Contents']:
        file_key = obj['Key']
        if file_key.endswith('.csv'):
            local_file_path = f"/tmp/{os.path.basename(file_key)}"
            s3.download_file(bucket, file_key, local_file_path)
            processed_df = preprocess_csv(local_file_path)
            output_key = file_key.replace(input_folder, output_folder)
            processed_file_path = f"/tmp/processed_{os.path.basename(file_key)}"
            processed_df.to_csv(processed_file_path, index=False)
            s3.upload_file(processed_file_path, bucket, output_key)
            os.remove(local_file_path)
            os.remove(processed_file_path)
    return {'statusCode': 200, 'body': json.dumps('Preprocessing and upload completed!')}

def preprocess_csv(file_path):
    df = pd.read_csv(file_path)
    for column in ['short_description', 'long_description', 'main_content', 'answer']:
        if column in df.columns:
            df[column] = df[column].apply(extract_text_and_videos)
    return df

def extract_text_and_videos(raw_html):
    if pd.isna(raw_html):
        return ''
    soup = BeautifulSoup(raw_html, "html.parser")
    video_urls = [iframe['src'] for iframe in soup.find_all('iframe', src=True)]
    for iframe in soup.find_all('iframe'):
        iframe.decompose()
    text = soup.get_text(separator=' ', strip=True)
    if video_urls:
        videos_text = ' | '.join([f"Video URL: {url}" for url in video_urls])
        text += f" [Videos: {videos_text}]"
    return text
