import os
import boto3

def send_message(message, var_name = 'QUEUE_URL'):
    client = boto3.client('sqs')
    client.send_message(
        QueueUrl = os.environ.get(var_name),
        MessageBody = message
    )
