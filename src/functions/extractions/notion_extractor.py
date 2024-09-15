import json
import os
from notion.client import NotionClient
import boto3
from src.utils.s3 import upload

notion_client = NotionClient(token_v2=os.environ["NOTION_TOKEN_V2"])

bucket = os.environ.get('BASE_S3_BUCKET_NAME') + 'extractions'
s3_folder = os.environ.get('NOTION_EXTRACTIONS_S3_FOLDER')

def main(event, context):
    tmp_dir = './tmp'
    if not os.path.exists(tmp_dir):
        os.makedirs(tmp_dir)
    databases_to_extract = get_databases_to_extract()
    print(f"Extraindo databases: {databases_to_extract}")
    for database_id in databases_to_extract:
        json_file = os.path.join(tmp_dir, f"{database_id}.json")
        extract_database_to_json(database_id, json_file)
        upload(json_file, bucket, f"{s3_folder}/{os.path.basename(json_file)}")
        os.remove(json_file)
    return {
        'statusCode': 200,
        'body': json.dumps('Extração e upload concluídos!')
    }

def extract_database_to_json(database_id, output_file):
    cv = notion_client.get_collection_view(database_id)
    rows = cv.collection.get_rows()
    data = []
    for row in rows:
        item = {
            "id": row.id,
            "title": row.title,
            # Add more properties as needed
        }
        data.append(item)
    
    with open(output_file, 'w') as f:
        json.dump(data, f)
    
    print(f"Database {database_id} extraída com sucesso para {output_file}")

def get_databases_to_extract():
    list_all_databases()
    return []

def list_all_databases():
    for space in notion_client.get_all_spaces():
        print(f"Space: {space.name}")
        for collection in space.collection_views:
            print(f"  Database: {collection.collection.name}")
            print(f"  ID: {collection.collection.id}")
            print(f"  URL: {collection.collection.get_browseable_url()}")
            print()
