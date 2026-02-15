# DynamoDB Table Schema Documentation

This document provides detailed information about all DynamoDB tables used in the Vani-Setu platform.

## Overview

The platform uses 4 DynamoDB tables:
1. **Schemes** - Verified government scheme data
2. **Users** - User profile information
3. **SchemeSummaries** - Cached LLM-generated summaries
4. **Interactions** - User interaction logs

All tables use **PAY_PER_REQUEST** billing mode for automatic scaling.

---

## 1. Schemes Table

**Purpose**: Store verified government scheme data with queryable indexes for deadline and geography-based filtering.

**Requirements**: 2.1, 2.2

### Primary Key
- **scheme_id** (String, HASH) - UUID identifier for the scheme

### Attributes

| Attribute | Type | Required | Description |
|-----------|------|----------|-------------|
| scheme_id | String | Yes | UUID - Primary key |
| name | String | Yes | Official scheme name |
| description | String | Yes | Official scheme description |
| deadline | String | Yes | ISO 8601 date (e.g., "2024-12-31") |
| eligibility_criteria | Map | Yes | Nested eligibility rules (see below) |
| required_documents | List\<String\> | Yes | List of required documents |
| benefits | String | Yes | Description of scheme benefits |
| application_process | String | Yes | How to apply |
| source_url | String | Yes | Official government source URL |
| last_updated | String | Yes | ISO 8601 timestamp |

### Eligibility Criteria Structure

```json
{
  "age_min": 18,
  "age_max": 35,
  "income_max": 500000,
  "gender": "All",
  "education_min": "Secondary",
  "occupation": ["Student", "Unemployed"],
  "geography": {
    "state": "Telangana",
    "districts": ["Hyderabad", "Warangal"]
  }
}
```

### Global Secondary Indexes

#### deadline-index
- **Purpose**: Query schemes by deadline for urgency-based sorting
- **Key Schema**: deadline (HASH)
- **Projection**: ALL
- **Use Case**: Find schemes expiring soon for urgency tagging

#### geography-index
- **Purpose**: Query schemes by state for location-based filtering
- **Key Schema**: state (HASH)
- **Projection**: ALL
- **Use Case**: Filter schemes available in user's state
- **Note**: The `state` attribute is extracted from `eligibility_criteria.geography.state`

### Example Item

```json
{
  "scheme_id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "Post Matric Scholarship for SC Students",
  "description": "Financial assistance for SC students pursuing post-matriculation studies",
  "deadline": "2024-06-30",
  "eligibility_criteria": {
    "age_min": 16,
    "age_max": 35,
    "income_max": 250000,
    "gender": "All",
    "education_min": "Secondary",
    "geography": {
      "state": "Telangana",
      "districts": []
    }
  },
  "required_documents": [
    "Caste Certificate",
    "Income Certificate",
    "Previous Year Marksheet",
    "Bank Account Details"
  ],
  "benefits": "Full tuition fee reimbursement and maintenance allowance",
  "application_process": "Apply online through ePASS portal",
  "source_url": "https://telanganaepass.cgg.gov.in/",
  "last_updated": "2024-01-15T10:30:00Z"
}
```

---

## 2. Users Table

**Purpose**: Store user profile data for eligibility matching and personalization.

**Requirements**: 1.1, 1.2, 1.3, 1.4

### Primary Key
- **user_id** (String, HASH) - UUID identifier for the user

### Attributes

| Attribute | Type | Required | Description |
|-----------|------|----------|-------------|
| user_id | String | Yes | UUID - Primary key |
| age | Number | Yes | User's age (0-120) |
| gender | String | Yes | "Male", "Female", or "Other" |
| income | Number | Yes | Annual income in INR |
| location | Map | Yes | State and district (see below) |
| education | String | Yes | Education level |
| occupation | String | Yes | User's occupation |
| preferred_language | String | Yes | "te", "hi", or "en" |
| created_at | String | Yes | ISO 8601 timestamp |
| updated_at | String | Yes | ISO 8601 timestamp |

### Location Structure

```json
{
  "state": "Telangana",
  "district": "Hyderabad"
}
```

### Valid Values

- **gender**: "Male", "Female", "Other"
- **education**: "None", "Primary", "Secondary", "Graduate", "Postgraduate"
- **preferred_language**: "te" (Telugu), "hi" (Hindi), "en" (English)

### Example Item

```json
{
  "user_id": "660e8400-e29b-41d4-a716-446655440001",
  "age": 22,
  "gender": "Female",
  "income": 300000,
  "location": {
    "state": "Telangana",
    "district": "Hyderabad"
  },
  "education": "Graduate",
  "occupation": "Student",
  "preferred_language": "te",
  "created_at": "2024-01-20T08:15:00Z",
  "updated_at": "2024-01-20T08:15:00Z"
}
```

---

## 3. SchemeSummaries Table

**Purpose**: Cache LLM-generated simplified scheme explanations to reduce API costs and improve response times.

**Requirements**: 5.5, 5.6, 11.1, 11.2, 11.3

### Primary Key
- **summary_id** (String, HASH) - Composite key format: `{scheme_id}#{language}`

### Attributes

| Attribute | Type | Required | Description |
|-----------|------|----------|-------------|
| summary_id | String | Yes | Composite key: "scheme_id#language" |
| scheme_id | String | Yes | UUID of the scheme |
| language | String | Yes | "te", "hi", or "en" |
| simplified_description | String | Yes | LLM-generated simple explanation |
| simplified_benefits | String | Yes | LLM-generated benefits summary |
| simplified_process | String | Yes | LLM-generated application steps |
| generated_at | String | Yes | ISO 8601 timestamp |
| scheme_version | String | Yes | Matches scheme.last_updated for cache invalidation |
| ttl | Number | Yes | Unix timestamp for auto-expiration |

### Time-To-Live (TTL)
- **Attribute**: ttl
- **Enabled**: Yes
- **Purpose**: Automatically delete expired cache entries
- **Default**: 30 days from generation

### Composite Key Format

The `summary_id` combines scheme_id and language:
```
summary_id = "550e8400-e29b-41d4-a716-446655440000#te"
```

This allows:
- Unique summaries per scheme per language
- Easy lookup: `get_item(summary_id="scheme_id#language")`
- Efficient cache invalidation per scheme

### Example Item

```json
{
  "summary_id": "550e8400-e29b-41d4-a716-446655440000#te",
  "scheme_id": "550e8400-e29b-41d4-a716-446655440000",
  "language": "te",
  "simplified_description": "ఎస్సీ విద్యార్థులకు 10వ తరగతి తర్వాత చదువుకు డబ్బు సహాయం",
  "simplified_benefits": "• పూర్తి ఫీజు తిరిగి చెల్లింపు\n• నెలవారీ భరణ భత్యం",
  "simplified_process": "1. ePASS వెబ్‌సైట్‌లో రిజిస్టర్ చేయండి\n2. అవసరమైన పత్రాలు అప్‌లోడ్ చేయండి\n3. దరఖాస్తు సమర్పించండి",
  "generated_at": "2024-01-20T09:00:00Z",
  "scheme_version": "2024-01-15T10:30:00Z",
  "ttl": 1711785600
}
```

---

## 4. Interactions Table

**Purpose**: Log user interactions for analytics, history tracking, and PII-anonymized insights.

**Requirements**: 7.5, 13.4

### Primary Key
- **interaction_id** (String, HASH) - UUID identifier for the interaction

### Attributes

| Attribute | Type | Required | Description |
|-----------|------|----------|-------------|
| interaction_id | String | Yes | UUID - Primary key |
| user_id | String | Yes | UUID of the user |
| scheme_id | String | Yes | UUID of the scheme |
| interaction_type | String | Yes | "view", "question", or "voice_input" |
| question | String | No | User's question (if type is "question") |
| response | String | No | System's answer (if type is "question") |
| timestamp | String | Yes | ISO 8601 timestamp |

### Global Secondary Indexes

#### user_id-index
- **Purpose**: Query all interactions for a specific user
- **Key Schema**: user_id (HASH)
- **Projection**: ALL
- **Use Case**: Retrieve user interaction history

### Valid Interaction Types
- **view**: User viewed scheme details
- **question**: User asked a question about a scheme
- **voice_input**: User used voice input

### Example Items

```json
{
  "interaction_id": "770e8400-e29b-41d4-a716-446655440002",
  "user_id": "660e8400-e29b-41d4-a716-446655440001",
  "scheme_id": "550e8400-e29b-41d4-a716-446655440000",
  "interaction_type": "view",
  "timestamp": "2024-01-20T09:15:00Z"
}
```

```json
{
  "interaction_id": "880e8400-e29b-41d4-a716-446655440003",
  "user_id": "660e8400-e29b-41d4-a716-446655440001",
  "scheme_id": "550e8400-e29b-41d4-a716-446655440000",
  "interaction_type": "question",
  "question": "What documents do I need?",
  "response": "You need: Caste Certificate, Income Certificate, Previous Year Marksheet, and Bank Account Details.",
  "timestamp": "2024-01-20T09:20:00Z"
}
```

---

## Access Patterns

### Common Query Patterns

#### 1. Get User Profile
```python
response = dynamodb.get_item(
    TableName='Users',
    Key={'user_id': {'S': user_id}}
)
```

#### 2. Get Scheme Details
```python
response = dynamodb.get_item(
    TableName='Schemes',
    Key={'scheme_id': {'S': scheme_id}}
)
```

#### 3. Get Cached Summary
```python
summary_id = f"{scheme_id}#{language}"
response = dynamodb.get_item(
    TableName='SchemeSummaries',
    Key={'summary_id': {'S': summary_id}}
)
```

#### 4. Query Schemes by Deadline
```python
response = dynamodb.query(
    TableName='Schemes',
    IndexName='deadline-index',
    KeyConditionExpression='deadline = :deadline',
    ExpressionAttributeValues={':deadline': {'S': '2024-06-30'}}
)
```

#### 5. Query Schemes by State
```python
response = dynamodb.query(
    TableName='Schemes',
    IndexName='geography-index',
    KeyConditionExpression='state = :state',
    ExpressionAttributeValues={':state': {'S': 'Telangana'}}
)
```

#### 6. Get User Interaction History
```python
response = dynamodb.query(
    TableName='Interactions',
    IndexName='user_id-index',
    KeyConditionExpression='user_id = :user_id',
    ExpressionAttributeValues={':user_id': {'S': user_id}}
)
```

---

## Data Integrity Rules

### Schemes Table
- ✅ All schemes must have a future deadline (past deadlines excluded from queries)
- ✅ Eligibility criteria must be complete and valid
- ✅ Source URL must be a valid government domain
- ✅ Last_updated timestamp used for cache invalidation

### Users Table
- ✅ Age must be between 0 and 120
- ✅ Income must be non-negative
- ✅ All required fields must be present
- ✅ Updated_at timestamp updated on every profile change

### SchemeSummaries Table
- ✅ Summary_id must match format: `{scheme_id}#{language}`
- ✅ Scheme_version must match source scheme's last_updated
- ✅ TTL set to 30 days from generation
- ✅ Invalidated when source scheme is updated

### Interactions Table
- ✅ PII must be anonymized before storage
- ✅ Timestamp must be in ISO 8601 format
- ✅ Interaction_type must be valid enum value

---

## Performance Considerations

### Schemes Table
- **GSI Usage**: Use deadline-index for urgency queries, geography-index for location filtering
- **Scan Avoidance**: Always use GetItem or Query operations, never Scan
- **Projection**: ALL projection on GSIs for complete data access

### SchemeSummaries Table
- **Cache Hit Rate**: Target >80% cache hit rate to minimize LLM costs
- **TTL Management**: Automatic cleanup of expired entries
- **Composite Key**: Enables O(1) lookup for cached summaries

### Interactions Table
- **Write-Heavy**: Optimized for high write throughput with PAY_PER_REQUEST
- **GSI for Reads**: user_id-index enables efficient history queries
- **Data Retention**: Consider implementing data lifecycle policies for old interactions

---

## Deployment

The tables are defined in `infrastructure/template.yaml` using AWS SAM.

### Deploy Command
```bash
cd infrastructure
sam build
sam deploy --guided
```

### Environment-Specific Tables
Tables are named with environment suffix:
- Dev: `vani-setu-schemes-dev`
- Prod: `vani-setu-schemes-prod`

---

## Related Files

- **Infrastructure**: `infrastructure/template.yaml` - CloudFormation definitions
- **Python Schemas**: `backend/schemas.py` - TypedDict definitions for type safety
- **Configuration**: `backend/config.py` - Table name configuration

---

## References

- **Requirements**: See `.kiro/specs/vani-setu/requirements.md`
- **Design**: See `.kiro/specs/vani-setu/design.md`
- **AWS DynamoDB**: https://docs.aws.amazon.com/dynamodb/
