import json
import os
import boto3
import uuid
from datetime import datetime, timezone
from twilio.rest import Client
from urllib.parse import parse_qs



region_name = os.environ.get("AWS_REGION", "us-east-1")
bedrock_agent_runtime_client = boto3.client("bedrock-agent-runtime", region_name=region_name)
dynamodb_client = boto3.client("dynamodb", region_name=region_name)

MEMORY_TABLE = os.environ.get("MEMORY_TABLE")
twilio_client = Client(os.environ['TWILIO_API_KEY'], os.environ['TWILIO_API_SECRET'], os.environ['TWILIO_ACCOUNT_SID'])

def main(event, context):
    # event =  {'resource': '/query', 'path': '/query', 'httpMethod': 'POST', 'headers': {'Accept': '*/*', 'CloudFront-Forwarded-Proto': 'https', 'CloudFront-Is-Desktop-Viewer': 'true', 'CloudFront-Is-Mobile-Viewer': 'false', 'CloudFront-Is-SmartTV-Viewer': 'false', 'CloudFront-Is-Tablet-Viewer': 'false', 'CloudFront-Viewer-ASN': '14618', 'CloudFront-Viewer-Country': 'US', 'Content-Type': 'application/x-www-form-urlencoded', 'Host': 'a3zqytx5mc.execute-api.us-east-1.amazonaws.com', 'I-Twilio-Idempotency-Token': 'c1fe270c-8427-492d-ac9e-1840ed5404f8', 'User-Agent': 'TwilioProxy/1.1', 'Via': '1.1 6470e4f88846ccba23ac958d39cf56d0.cloudfront.net (CloudFront)', 'X-Amz-Cf-Id': 'bsh7uU7yTAbAW60lV6EZzeS69_fXFSXN8rTbp-44PbRPnbGjIuGzkw==', 'X-Amzn-Trace-Id': 'Root=1-672d86e8-24fd0fc52962f503413bb5ac', 'X-Forwarded-For': '54.91.119.145, 3.172.32.48', 'X-Forwarded-Port': '443', 'X-Forwarded-Proto': 'https', 'X-Home-Region': 'us1', 'X-Twilio-Signature': 'Vr/V13KvaMnfWi6/iDmlkZhjOpw='}, 'multiValueHeaders': {'Accept': ['*/*'], 'CloudFront-Forwarded-Proto': ['https'], 'CloudFront-Is-Desktop-Viewer': ['true'], 'CloudFront-Is-Mobile-Viewer': ['false'], 'CloudFront-Is-SmartTV-Viewer': ['false'], 'CloudFront-Is-Tablet-Viewer': ['false'], 'CloudFront-Viewer-ASN': ['14618'], 'CloudFront-Viewer-Country': ['US'], 'Content-Type': ['application/x-www-form-urlencoded'], 'Host': ['a3zqytx5mc.execute-api.us-east-1.amazonaws.com'], 'I-Twilio-Idempotency-Token': ['c1fe270c-8427-492d-ac9e-1840ed5404f8'], 'User-Agent': ['TwilioProxy/1.1'], 'Via': ['1.1 6470e4f88846ccba23ac958d39cf56d0.cloudfront.net (CloudFront)'], 'X-Amz-Cf-Id': ['bsh7uU7yTAbAW60lV6EZzeS69_fXFSXN8rTbp-44PbRPnbGjIuGzkw=='], 'X-Amzn-Trace-Id': ['Root=1-672d86e8-24fd0fc52962f503413bb5ac'], 'X-Forwarded-For': ['54.91.119.145, 3.172.32.48'], 'X-Forwarded-Port': ['443'], 'X-Forwarded-Proto': ['https'], 'X-Home-Region': ['us1'], 'X-Twilio-Signature': ['Vr/V13KvaMnfWi6/iDmlkZhjOpw=']}, 'queryStringParameters': None, 'multiValueQueryStringParameters': None, 'pathParameters': None, 'stageVariables': None, 'requestContext': {'resourceId': 'cc2d2p', 'resourcePath': '/query', 'httpMethod': 'POST', 'extendedRequestId': 'A6IEbHIQIAMEcBQ=', 'requestTime': '08/Nov/2024:03:35:04 +0000', 'path': '/dev/query', 'accountId': '175838582288', 'protocol': 'HTTP/1.1', 'stage': 'dev', 'domainPrefix': 'a3zqytx5mc', 'requestTimeEpoch': 1731036904721, 'requestId': '6cb264e9-3934-4418-a274-ac1b7be549b6', 'identity': {'cognitoIdentityPoolId': None, 'accountId': None, 'cognitoIdentityId': None, 'caller': None, 'sourceIp': '54.91.119.145', 'principalOrgId': None, 'accessKey': None, 'cognitoAuthenticationType': None, 'cognitoAuthenticationProvider': None, 'userArn': None, 'userAgent': 'TwilioProxy/1.1', 'user': None}, 'domainName': 'a3zqytx5mc.execute-api.us-east-1.amazonaws.com', 'deploymentId': 'mzf3g3', 'apiId': 'a3zqytx5mc'}, 'body': 'SmsMessageSid=SMfa2028a4cb47b0d7ca36bd8053646e1e&NumMedia=0&ProfileName=Rodrigo+Cardoso&MessageType=text&SmsSid=SMfa2028a4cb47b0d7ca36bd8053646e1e&WaId=5518981294701&SmsStatus=received&Body=Me+de+o+passo+a+passo+disso&To=whatsapp%3A%2B552120186953&MessagingServiceSid=MG4f24e65cb638e927f57027fb27e038ad&NumSegments=1&ReferralNumMedia=0&MessageSid=SMfa2028a4cb47b0d7ca36bd8053646e1e&AccountSid=AC803e0f2c59af7ca30e1d91018e8826cd&From=whatsapp%3A%2B5518981294701&ApiVersion=2010-04-01', 'isBase64Encoded': False}
    body = parse_qs(event["body"])
    message_content = body.get("Body", [""])[0]
    sender = body.get("From", [""])[0]
    phone_number = extract_whatsapp_number(sender)
    if not is_authorized_number(phone_number):
        return { "statusCode": 403, "body": json.dumps({"message": "Número não autorizado para usar este serviço."})}
    query = message_content
    knowledge_base_id = os.environ.get("KNOWLEDGE_BASE_ID")
    model_arn = os.environ.get("TEXT_GENERATION_MODEL_ARN")
    if not query or not knowledge_base_id or not model_arn:
        return { "statusCode": 400, "body": json.dumps({"message": "Os parâmetros 'query', 'knowledgeBaseId' e 'modelArn' são obrigatórios."})}
    try:
        conversation_history = load_conversation_history(phone_number)
        generated_text, contexts, full_query = retrieve_and_generate_with_memory(query, conversation_history, knowledge_base_id, model_arn)
        save_to_conversation_history(phone_number, query, generated_text, contexts, full_query)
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
    return generated_text, contexts, full_query


def load_conversation_history(conversation_id):
    today = datetime.now(timezone.utc).strftime("%Y/%m/%d")
    response = dynamodb_client.query(
        TableName=MEMORY_TABLE,
        KeyConditionExpression="conversation_id = :cid",
        FilterExpression="begins_with(date_str, :today)",
        ExpressionAttributeValues={
            ":cid": {"S": conversation_id},
            ":today": {"S": today}
        }
    )
    return [{
        "type": item["message_type"]["S"],
        "content": item["content"]["S"],
        "generated_response": item.get("generated_response", {}).get("S")
    } for item in response.get("Items", [])]

def save_to_conversation_history(conversation_id, user_input, generated_response, contexts, full_query):
    current_time = datetime.now(timezone.utc)
    date_str = current_time.strftime("%Y/%m/%d %H:%M:%S")
    formatted_contexts = [{"S": str(context)} for context in contexts]
    dynamodb_client.put_item(
        TableName=MEMORY_TABLE,
        Item={
            "conversation_id": {"S": conversation_id},
            "message_id": {"S": str(uuid.uuid4())},
            "date_str": {"S": date_str},
            "message_type": {"S": "user"},
            "content": {"S": user_input},
            "contexts": {"L": formatted_contexts},
            "generated_response": {"S": generated_response},
            "full_query": {"S": full_query}
        }
    )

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
        print(f"Erro ao enviar mensagem para o WhatsApp: {str(e)}")


def format_phone(val):
    n = len(val)
    if n == 11:
        return '55' + val
    if n == 9:
        return '5521' + val
    if n == 10:
        return '55' + val[:2] + '9' + val[2:]
    return val

def extract_whatsapp_number(sender):
    return sender.replace('whatsapp:+', '')

def is_authorized_number(phone_number):
    authorized_numbers = ['5518981294701']
    print("phone_number = ", phone_number)
    return phone_number in authorized_numbers

def build_query_with_history(query, conversation_history):
    full_query = ("Contexto: Você é um assistente de suporte ao cliente. "
                  "Forneça respostas concisas e diretas, focando no problema principal do cliente. "
                  "Evite detalhes excessivos e divida as respostas em tópicos quando possível.\n\n"
                  "Histórico de Conversa:\n")
    for message in conversation_history:
        full_query += f"Usuário: {message['content']}\n"
        if message.get('generated_response'):
            full_query += f"Assistente: {message['generated_response']}\n"
    full_query += f"\nUsuário: {query}"
    return full_query