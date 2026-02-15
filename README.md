# Vani-Setu - AI Opportunity Intelligence Platform

An AI-powered platform that bridges the gap between citizens and government welfare schemes. Vani-Setu matches users to relevant schemes, explains them in simple local language (text and voice), prioritizes by urgency, and prevents missed deadlines.

## Features

- **Smart Matching**: AI-powered eligibility matching with confidence scores
- **Deadline Awareness**: Urgency-based prioritization to prevent missed opportunities
- **Multilingual Support**: Telugu, Hindi, and English with voice interaction
- **Anti-Hallucination Architecture**: LLMs only transform verified data, never generate facts
- **Voice-First Accessibility**: Full voice interaction for users with limited literacy

## Architecture

Four-layer serverless architecture on AWS:

1. **Data Layer**: DynamoDB tables and S3 buckets for verified scheme data
2. **Intelligence Layer**: AWS Bedrock (Claude 3), Transcribe, and Polly for AI capabilities
3. **Application Layer**: Lambda functions exposing REST APIs via API Gateway
4. **Interface Layer**: React + TypeScript web application

## Project Structure

```
vani-setu/
├── backend/              # Python Lambda functions
├── frontend/             # React + TypeScript web app
├── infrastructure/       # AWS SAM templates
├── tests/               # Unit, property, and integration tests
└── .kiro/specs/         # Requirements, design, and tasks
```

## Quick Start

### Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

### Infrastructure Deployment

```bash
cd infrastructure
sam build
sam deploy --guided
```

## Testing

### Backend Tests

```bash
cd backend
pytest ../tests/
```

### Frontend Tests

```bash
cd frontend
npm test
```

## Requirements

- Python 3.11+
- Node.js 18+
- AWS CLI configured
- AWS SAM CLI

## Documentation

- [Requirements](.kiro/specs/vani-setu/requirements.md)
- [Design Document](.kiro/specs/vani-setu/design.md)
- [Implementation Tasks](.kiro/specs/vani-setu/tasks.md)

## License

MIT
