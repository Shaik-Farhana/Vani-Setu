# Vani-Setu Infrastructure

AWS SAM templates for deploying the Vani-Setu platform.

## Prerequisites

- AWS CLI configured with appropriate credentials
- AWS SAM CLI installed
- Python 3.11 or later

## Deployment

### Deploy to Development

```bash
sam build
sam deploy --guided --config-env dev
```

### Deploy to Production

```bash
sam build
sam deploy --guided --config-env prod
```

## Resources Created

- DynamoDB Tables: Schemes, Users, SchemeSummaries, Interactions
- S3 Buckets: Schemes storage, Static assets
- Lambda Functions: 6 API handlers
- API Gateway: REST API with CORS enabled

## Environment Variables

The following environment variables are automatically configured:

- `ENVIRONMENT`: dev or prod
- `SCHEMES_TABLE`: DynamoDB table name for schemes
- `USERS_TABLE`: DynamoDB table name for users
- `SUMMARIES_TABLE`: DynamoDB table name for cached summaries
- `INTERACTIONS_TABLE`: DynamoDB table name for interactions
- `SCHEMES_BUCKET`: S3 bucket name for scheme documents
- `ASSETS_BUCKET`: S3 bucket name for static assets
- `AWS_REGION_NAME`: AWS region
