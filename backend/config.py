"""
Configuration module for Vani-Setu backend.
"""
import os

# Environment
ENVIRONMENT = os.environ.get('ENVIRONMENT', 'dev')

# AWS Region
AWS_REGION = os.environ.get('AWS_REGION_NAME', 'us-east-1')

# DynamoDB Tables
SCHEMES_TABLE = os.environ.get('SCHEMES_TABLE', f'vani-setu-schemes-{ENVIRONMENT}')
USERS_TABLE = os.environ.get('USERS_TABLE', f'vani-setu-users-{ENVIRONMENT}')
SUMMARIES_TABLE = os.environ.get('SUMMARIES_TABLE', f'vani-setu-summaries-{ENVIRONMENT}')
INTERACTIONS_TABLE = os.environ.get('INTERACTIONS_TABLE', f'vani-setu-interactions-{ENVIRONMENT}')

# DynamoDB Global Secondary Indexes
SCHEMES_DEADLINE_INDEX = 'deadline-index'
SCHEMES_GEOGRAPHY_INDEX = 'geography-index'
INTERACTIONS_USER_INDEX = 'user_id-index'

# S3 Buckets
SCHEMES_BUCKET = os.environ.get('SCHEMES_BUCKET', f'vani-setu-schemes-{ENVIRONMENT}')
ASSETS_BUCKET = os.environ.get('ASSETS_BUCKET', f'vani-setu-assets-{ENVIRONMENT}')

# AWS Bedrock
BEDROCK_MODEL_ID = 'anthropic.claude-3-sonnet-20240229-v1:0'
BEDROCK_TEMPERATURE = 0.3

# Voice Processing
TRANSCRIBE_LANGUAGE_CODES = {
    'te': 'te-IN',
    'hi': 'hi-IN',
    'en': 'en-IN'
}

POLLY_VOICE_IDS = {
    'te': 'Aditi',  # Hindi voice, Telugu not available
    'hi': 'Aditi',
    'en': 'Raveena'
}

# Timeouts and Retries
LLM_TIMEOUT = 30
LLM_MAX_RETRIES = 3
LLM_RETRY_DELAYS = [1, 2, 4]  # Exponential backoff in seconds

# Cache Settings
CACHE_TTL_DAYS = 30
