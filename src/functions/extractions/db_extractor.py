import json
import pandas as pd
import boto3
import os
from src.utils.db import get_connection, select
from src.utils.s3 import upload

connection = get_connection(service_name='arccanet-infra', ignore_local=False)
cursor = connection.cursor()

bucket = os.environ.get('BASE_S3_BUCKET_NAME') + 'extractions'
s3_folder = os.environ.get('DB_EXTRACTIONS_S3_FOLDER')

# app_prefixes = [
#     'almocogratis', 'announcements', 'brands', 'channels', 'courses', 'customers', 'customersuccess', 
#     'deliverydireto', 'facebook', 'financial', 'forms', 'gcom', 'goals', 'google', 'helpdesk', 
#     'ifood', 'jotaja', 'pos', 'products', 'rappi', 'reclameaqui', 'saipos', 'sales', 'stores', 
#     'tasks', 'timecard', 'tripadvisor', 'vmarket'
# ]

app_prefixes = ["courses"]

def main(event, context):
    tmp_dir = './tmp'
    if not os.path.exists(tmp_dir):
        os.makedirs(tmp_dir)
    tables_to_extract = get_tables_to_extract()
    print(f"Extraindo tabelas: {tables_to_extract}")
    for table in tables_to_extract:
        csv_file = os.path.join(tmp_dir, f"{table}.csv")
        extract_table_to_csv(table, csv_file)
        upload(csv_file, bucket, f"{s3_folder}/{os.path.basename(csv_file)}")
        os.remove(csv_file)
    return {
        'statusCode': 200,
        'body': json.dumps('Extração e upload concluídos!')
    }

def extract_table_to_csv(table_name, output_file):
    query = f"SELECT * FROM {table_name}"
    cursor.execute(query)
    rows = cursor.fetchall()
    columns = [desc[0] for desc in cursor.description]
    df = pd.DataFrame(rows, columns=columns)
    df.to_csv(output_file, index=False)
    print(f"Tabela {table_name} extraída com sucesso para {output_file}")

def get_tables_to_extract():
    query = "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'"
    cursor.execute(query)
    rows = cursor.fetchall()
    tables = [row[0] for row in rows]
    tables_to_extract = [table for table in tables if any(table.startswith(prefix) for prefix in app_prefixes)]
    return tables_to_extract
