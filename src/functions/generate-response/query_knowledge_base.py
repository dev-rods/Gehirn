import json
import os
import boto3
import uuid
import time
import logging
from twilio.rest import Client
from urllib.parse import parse_qs



region_name = os.environ.get("AWS_REGION", "us-east-1")
bedrock_agent_runtime_client = boto3.client("bedrock-agent-runtime", region_name=region_name)
dynamodb_client = boto3.client("dynamodb", region_name=region_name)

MEMORY_TABLE = os.environ.get("MEMORY_TABLE")
twilio_client = Client(os.environ['TWILIO_API_KEY'], os.environ['TWILIO_API_SECRET'], os.environ['TWILIO_ACCOUNT_SID'])



def main(event, context):
    query = "Qual foi a minha pergunta anterior?"
    print("event = ", event)
    body = parse_qs(event["body"])
    message_content = body.get("Body", [""])[0]
    sender = body.get("From", [""])[0] 
    query = message_content
    testing_integration = True
    if testing_integration:
        send_whatsapp_message(sender, query)
        return {
            "statusCode": 200,
            "body": json.dumps({"message": "Resposta enviada para o WhatsApp"})
        }
    knowledge_base_id = os.environ.get("KNOWLEDGE_BASE_ID")
    model_arn = os.environ.get("TEXT_GENERATION_MODEL_ARN")
    conversation_id = event.get("pathParameters", {}).get("conversationid", "default_conversation")
    if not query or not knowledge_base_id or not model_arn:
        return {
            "statusCode": 400,
            "body": json.dumps({"message": "Os parâmetros 'query', 'knowledgeBaseId' e 'modelArn' são obrigatórios."})
        }
    try:
        conversation_history = load_conversation_history(conversation_id)
        generated_text, contexts = retrieve_and_generate_with_memory(query, conversation_history, knowledge_base_id, model_arn)
        save_to_conversation_history(conversation_id, query, generated_text)
        # save_response_to_file(generated_text, contexts, filename="resposta_formatada.json")
        # save_response_to_html(generated_text, contexts, filename="resposta_formatada.html")
        send_whatsapp_message(sender, generated_text)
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

def retrieve_and_generate_with_memory(query, conversation_history, knowledge_base_id, model_arn):
    full_query = build_query_with_history(query, conversation_history)
    response = bedrock_agent_runtime_client.retrieve_and_generate(
        input={
            "text": full_query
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
    contexts = [reference["content"]["text"] for citation in citations for reference in citation["retrievedReferences"]]
    return generated_text, contexts

def build_query_with_history(query, conversation_history):
    full_query = "Histórico de Conversa:\n"
    print(conversation_history)
    for message in conversation_history:
        full_query += f"{message['type']}: {message['content']}\n"
    full_query += f"\nUsuário: {query}"
    return full_query

def load_conversation_history(conversation_id):
    response = dynamodb_client.query(
        TableName=MEMORY_TABLE,
        KeyConditionExpression="conversation_id = :cid",
        ExpressionAttributeValues={":cid": {"S": conversation_id}}
    )
    return [{"type": item["message_type"]["S"], "content": item["content"]["S"]} for item in response.get("Items", [])]

def save_to_conversation_history(conversation_id, user_input, generated_response):
    timestamp = int(time.time() * 1000)
    dynamodb_client.put_item(
        TableName=MEMORY_TABLE,
        Item={
            "conversation_id": {"S": conversation_id},
            "message_id": {"S": str(uuid.uuid4())},
            "timestamp": {"N": str(timestamp)},
            "message_type": {"S": "user"},
            "content": {"S": user_input}
        }
    )
    dynamodb_client.put_item(
        TableName=MEMORY_TABLE,
        Item={
            "conversation_id": {"S": conversation_id},
            "message_id": {"S": str(uuid.uuid4())},
            "timestamp": {"N": str(timestamp + 1)},
            "message_type": {"S": "assistant"},
            "content": {"S": generated_response}
        }
    )

def save_response_to_file(generated_text, contexts, filename="response.json"):
    response_data = {
        "generatedText": generated_text,
        "contexts": contexts
    }
    with open(filename, "w", encoding="utf-8") as file:
        json.dump(response_data, file, ensure_ascii=False, indent=4)
    print(f"Resposta salva no arquivo {filename} de forma legível.")

def save_response_to_html(generated_text, contexts, filename="response.html"):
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
    with open(filename, "w", encoding="utf-8") as file:
        file.write(html_template)
    print(f"Resposta salva no arquivo {filename} de forma legível.")

def generate_contexts_html(contexts):
    context_html = ""
    for i, context in enumerate(contexts):
        context_html += f"<div class='section'><h3>Contexto {i+1}</h3><p>{context}</p></div>"
    return context_html

def send_whatsapp_message(to, message):
    try:
        message = twilio_client.messages.create(
            body=message,
            from_='whatsapp:' + os.environ['TWILIO_WHATSAPP_SENDER'],
            messaging_service_sid=os.environ['TWILIO_MESSAGING_SERVICE_SID'],
            to=to
        )
        print('message sent with sid', message.sid)       
    except Exception as e:
        logging.exception(e)


def format_phone(val):
    n = len(val)
    if n == 11:
        return '55' + val
    if n == 9:
        return '5521' + val
    if n == 10:
        return '55' + val[:2] + '9' + val[2:]
    return val