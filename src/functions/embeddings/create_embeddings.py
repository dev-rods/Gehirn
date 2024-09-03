import os
import json
import pandas as pd
import numpy as np
import openai
import tiktoken
import boto3
from psycopg2.extras import execute_values
from pgvector.psycopg2 import register_vector
from src.utils.db import get_connection, get_parameter
from src.utils.s3 import download_files_with_prefix
from langchain_aws.embeddings import BedrockEmbeddings


connection = get_connection(service_name='nola-gehirn', ignore_local=False)
cursor = connection.cursor()
openai.api_key = get_parameter("nola-gehirn-open-ai-key")
bucket = os.environ.get('BASE_S3_BUCKET_NAME') + 'extractions'
s3_folder = os.environ.get('DB_EXTRACTIONS_S3_FOLDER')

csv_columns = {
    'courses_coursefaq.csv': ['question', 'answer'],
    'courses_courselearningtrail.csv': ['name', 'description'],
    'courses_coursemodule.csv': ['title', 'main_content'],
    'courses_course.csv': ['name', 'description']
}

def main(event, context):
    initialize_pgvector(connection)
    register_vector(connection)
    prefix = 'courses'
    download_files_with_prefix(bucket, s3_folder, prefix, './tmp')
    tables_to_process = [f for f in os.listdir('./tmp') if f.startswith(prefix) and f.endswith('.csv')]
    embeddings = get_bedrock_embeddings()
    for table_csv in tables_to_process:
        if table_csv in csv_columns:
            df = pd.read_csv(f'./tmp/{table_csv}')
            for col in csv_columns[table_csv]:
                if col in df.columns:
                    df[col] = df[col].astype(str).fillna('')  # Ensure all values are strings and replace NaN with empty strings
                    df[f'embedding_{col}'] = df[col].apply(lambda x: embeddings.embed_query(x))
                    store_embeddings(df, col, f'embedding_{col}', table_csv)
    
    return {
        'statusCode': 200,
        'body': json.dumps('Embedding creation and storage process completed successfully!')
    }

def get_bedrock_embeddings():
    bedrock_runtime = boto3.client(
        service_name="bedrock-runtime",
        region_name="us-east-1",
    )
    return BedrockEmbeddings(
        client=bedrock_runtime,
        model_id=os.environ["EmbeddingModelId"],
    )


def get_total_embeddings_cost(df, text_column):
    total_tokens = sum(df[text_column].apply(num_tokens_from_string))
    total_cost = total_tokens / 1000 * 0.0001
    return total_cost

def num_tokens_from_string(string, encoding_name="cl100k_base"):
    if not string:
        return 0
    encoding = tiktoken.get_encoding(encoding_name)
    return len(encoding.encode(string))

def get_embeddings(text):
    response = openai.Embedding.create(
        model="text-embedding-ada-002",
        input=[text.replace("\n", " ")]
    )
    return response['data'][0]['embedding']

def store_embeddings(df, text_column, embedding_column, source_table):
    metadata_list = []
    embedding_list = []
    for index, row in df.iterrows():
        metadata_list.append((
            source_table,
            index,  # Assuming index can be used as source_id
            row['title'] if 'title' in row else None,
            row[text_column],
            row['url'] if 'url' in row else None
        ))
    # Insert metadata and get the generated ids
    metadata_insert_query = """
        INSERT INTO embedding_metadata (source_table, source_id, title, content, url)
        VALUES %s RETURNING id
    """
    ids = execute_values(cursor, metadata_insert_query, metadata_list, fetch=True)
    connection.commit()
    for i, row in enumerate(df.iterrows()):
        embedding_list.append((
            ids[i][0],  # Metadata id
            np.array(row[1][embedding_column])
        ))
    execute_values(cursor, "INSERT INTO embeddings (metadata_id, embedding) VALUES %s", embedding_list)
    connection.commit()
    for i, row in enumerate(df.iterrows()):
        embedding_list.append((
            ids[i][0],  # Metadata id
            np.array(row[1][embedding_column])
        ))
    execute_values(cursor, "INSERT INTO embeddings (metadata_id, embedding) VALUES %s", embedding_list)
    connection.commit()

def initialize_pgvector(connection):
    try:
        cursor.execute("CREATE EXTENSION IF NOT EXISTS vector")
        connection.commit()
    except Exception as e:
        print(f"Erro ao criar a extensão pgvector: {e}")