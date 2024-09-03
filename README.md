# Update requirements:
pip freeze > requirements.txt

# Query model:
serverless invoke local -f query-knowledge-base --aws-profile dev-rods --stage dev 