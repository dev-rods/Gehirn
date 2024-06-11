import os
import json
import pandas as pd
import numpy as np
import openai
import tiktoken
from psycopg2.extras import execute_values
from pgvector.psycopg2 import register_vector
from src.utils.db import get_connection

connection = get_connection(service_name='nola-gehirn', ignore_local=False)
cursor = connection.cursor()
openai.api_key = os.environ.get('OPENAI_API_KEY')

register_vector(connection)

def lambda_handler(event, context):
    # Carregar dados das tabelas CSV
    tables_to_process = ["almocogratis.csv", "announcements.csv"]  # Adicione todas as tabelas que deseja processar
    for table_csv in tables_to_process:
        df = pd.read_csv(f'./tmp/{table_csv}')
        
        # Calcular custo total
        total_cost = get_total_embeddings_cost(df)
        print(f"Estimated price to embed content of {table_csv} = ${total_cost}")

        # Criar embeddings e armazenar no banco
        df_new = create_embeddings(df)
        store_embeddings(df_new)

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
    execute_values(cur, "INSERT INTO embeddings (title, url, content, tokens, embedding) VALUES %s", data_list)
    conn.commit()

# Fechar conexão após execução
def close_connection():
    cur.close()
    conn.close()

# Register the function to run when the script exits
import atexit
atexit.register(close_connection)
