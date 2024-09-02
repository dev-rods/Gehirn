import json
import os
import boto3

region_name = os.environ.get("AWS_REGION", "us-east-1")
bedrock_agent_runtime_client = boto3.client("bedrock-agent-runtime", region_name=region_name)

def main(event, context):
    query = "Quais os pontos essenciais a serem observados no gestor de pedidos?"
    knowledge_base_id = os.environ.get("KNOWLEDGE_BASE_ID")
    model_arn = os.environ.get("TEXT_GENERATION_MODEL_ARN")
    if not query or not knowledge_base_id or not model_arn:
        return {
            "statusCode": 400,
            "body": json.dumps({"message": "Os parâmetros 'query', 'knowledgeBaseId' e 'modelArn' são obrigatórios."})
        }
    try:
        generated_text, contexts = retrieve_and_generate(query, knowledge_base_id, model_arn)
        save_response_to_file(generated_text, contexts, filename="resposta_formatada.json")
        save_response_to_html(generated_text, contexts, filename="resposta_formatada.html")

        return {
            "statusCode": 200,
            "body": json.dumps({
                "generatedText": generated_text,
                "contexts": contexts
            })
        }
    except Exception as e:
        print(f"Erro ao realizar a consulta na Base de Conhecimento: {str(e)}")
        return {
            "statusCode": 500,
            "body": json.dumps({"message": f"Erro ao realizar a consulta na Base de Conhecimento: {str(e)}"})
        }

def retrieve_and_generate(query, knowledge_base_id, model_arn):
    response = bedrock_agent_runtime_client.retrieve_and_generate(
        input={
            "text": query
        },
        retrieveAndGenerateConfiguration={
            "type": "KNOWLEDGE_BASE",
            "knowledgeBaseConfiguration": {
                "knowledgeBaseId": knowledge_base_id,
                "modelArn": model_arn
            }
        }
    )
    
    generated_text = response["output"]["text"]
    citations = response["citations"]
    contexts = []
    for citation in citations:
        retrievedReferences = citation["retrievedReferences"]
        for reference in retrievedReferences:
            contexts.append(reference["content"]["text"])
    
    return generated_text, contexts

def retrieve_relevant_documents(query, knowledge_base_id):
    response = bedrock_agent_runtime_client.retrieve(
        retrievalQuery={
            "text": query
        },
        knowledgeBaseId=knowledge_base_id,
        retrievalConfiguration={
            "vectorSearchConfiguration": {
                "numberOfResults": 3
            }
        }
    )

    return response["retrievalResults"]

def save_response_to_file(generated_text, contexts, filename="response.json"):
    response_data = {
        "generatedText": generated_text,
        "contexts": contexts
    }
    
    # Salva o JSON formatado com indentação para legibilidade
    with open(filename, "w", encoding="utf-8") as file:
        json.dump(response_data, file, ensure_ascii=False, indent=4)
    
    print(f"Resposta salva no arquivo {filename} de forma legível.")

def save_response_to_html(generated_text, contexts, filename="response.html"):
    # Template básico HTML
    html_template = f"""
    <!DOCTYPE html>
    <html lang="pt-BR">
    <head>
        <meta charset="UTF-8">
        <title>Resposta Formatada</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; }}
            .section {{ margin-bottom: 40px; }}
            h2 {{ color: #333; }}
            p {{ color: #555; }}
            iframe {{ width: 100%; height: 400px; }}
        </style>
    </head>
    <body>
        <div class="section">
            <h2>Texto Gerado</h2>
            <p>{generated_text}</p>
        </div>
        <div class="section">
            <h2>Contextos Recuperados</h2>
            {generate_contexts_html(contexts)}
        </div>
    </body>
    </html>
    """

    # Salva o HTML formatado em um arquivo
    with open(filename, "w", encoding="utf-8") as file:
        file.write(html_template)

    print(f"Resposta salva no arquivo {filename} de forma legível.")

def generate_contexts_html(contexts):
    # Gera o HTML para cada contexto
    context_html = ""
    for i, context in enumerate(contexts):
        context_html += f"<div class='section'><h3>Contexto {i+1}</h3><p>{context}</p></div>"
    return context_html