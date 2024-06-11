import os
import json
import pandas as pd
import numpy as np
import openai
import tiktoken
from psycopg2.extras import execute_values
from pgvector.psycopg2 import register_vector
from src.utils.db import get_connection, get_parameter
from src.utils.s3 import download_files_with_prefix

connection = get_connection(service_name='nola-gehirn', ignore_local=False)
cursor = connection.cursor()
openai.api_key = get_parameter("nola-gehirn-open-ai-key")
bucket = os.environ.get('BASE_S3_BUCKET_NAME') + 'extractions'
s3_folder = os.environ.get('DB_EXTRACTIONS_S3_FOLDER')

def main(event, context):
    initialize_pgvector(connection)
    register_vector(connection)
    prefix = 'courses'
    download_files_with_prefix(bucket, s3_folder, prefix, './tmp')
    tables_to_process = [f for f in os.listdir('./tmp') if f.startswith(prefix) and f.endswith('.csv')]
    for table_csv in tables_to_process:
        df = pd.read_csv(f'./tmp/{table_csv}')
        total_cost = get_total_embeddings_cost(df)
        print(f"Total cost for embeddings creation: {total_cost}")
        # df_new = create_embeddings(df)
        # store_embeddings(df_new)

    return {
        'statusCode': 200,
        'body': json.dumps('Embedding creation and storage process completed successfully!')
    }

def get_total_embeddings_cost(df):
    total_tokens = sum(df['content'].apply(num_tokens_from_string))
    total_cost = total_tokens / 1000 * 0.0001
    return total_cost

def num_tokens_from_string(string, encoding_name="cl100k_base"):
    if not string:
        return 0
    encoding = tiktoken.get_encoding(encoding_name)
    return len(encoding.encode(string))

def create_embeddings(df):
    new_list = []
    for i, row in df.iterrows():
        text = row['content']
        embedding = get_embeddings(text)
        new_list.append([row['title'], row['content'], row['url'], num_tokens_from_string(text), embedding])
    df_new = pd.DataFrame(new_list, columns=['title', 'content', 'url', 'tokens', 'embeddings'])
    return df_new

def get_embeddings(text):
    response = openai.Embedding.create(
        model="text-embedding-ada-002",
        input=text.replace("\n", " ")
    )
    return response['data'][0]['embedding']

def store_embeddings(df):
    data_list = [(row['title'], row['url'], row['content'], int(row['tokens']), np.array(row['embeddings'])) for index, row in df.iterrows()]
    execute_values(cursor, "INSERT INTO embeddings (title, url, content, tokens, embedding) VALUES %s", data_list)
    connection.commit()

def initialize_pgvector(connection):
    try:
        cursor.execute("CREATE EXTENSION IF NOT EXISTS vector")
        connection.commit()
    except Exception as e:
        print(f"Erro ao criar a extensão pgvector: {e}")