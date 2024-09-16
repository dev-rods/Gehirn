# Update requirements:
pip freeze > requirements.txt



# Commands
## Deploy:
serverless deploy -s dev --aws-profile dev-rods

## Deploy function:
serverless deploy function --function <FUNCTIONNAME> --aws-profile dev-rods --stage dev

## Start ingestion job
serverless invoke local -f video-extractor --aws-profile dev-rods --stage dev

## Pre processing csv's
serverless invoke local -f pre-proccessing-extractions --aws-profile dev-rods --stage dev 

## Create data source
serverless invoke local -f create-data-source --aws-profile dev-rods --stage dev

## Start ingestion job
serverless invoke local -f start-ingestion-job --aws-profile dev-rods --stage dev

## Query model:
serverless invoke local -f query-knowledge-base --aws-profile dev-rods --stage dev 

## Extract data from notion:
serverless invoke local -f notion-extractor --aws-profile dev-rods --stage dev 
