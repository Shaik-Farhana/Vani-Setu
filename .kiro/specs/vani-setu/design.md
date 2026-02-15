# Design Document: Vani-Setu - AI Opportunity Intelligence Platform

## Overview

Vani-Setu is a serverless, AI-powered platform built on AWS that connects citizens with government welfare schemes. The architecture follows a four-layer design pattern: Data Layer, Intelligence Layer, Application Layer, and Interface Layer. The system prioritizes data integrity through an anti-hallucination architecture where LLMs only transform verified data, never generate facts.

### Key Design Principles

1. **Serverless-First**: Leverage AWS Lambda and managed services for automatic scaling and reduced operational overhead
2. **AI as Transformer**: LLMs simplify and translate verified data, never generate scheme facts
3. **Voice-First Accessibility**: Support voice interaction for users with limited literacy
4. **Deadline Awareness**: Prioritize schemes by urgency to prevent missed opportunities
5. **Multilingual Support**: Native support for Telugu, Hindi, and English
6. **Cost Optimization**: Aggressive caching to minimize LLM API calls

## Architecture

### Layer 1: Data Layer

**Purpose**: Store and manage verified government scheme data and user information.

**Components**:

1. **S3 Buckets**:
   - `vani-setu-schemes-raw`: Stores original PDF documents and JSON files from government sources
   - `vani-setu-assets`: Stores static web assets for the React application

2. **DynamoDB Tables**:
   - `Schemes`: Structured scheme data with GSI on deadline and geography
   - `Users`: User profile data with partition key on user_id
   - `SchemeSummaries`: Cached LLM-generated summaries with composite key (scheme_id, language)
   - `Interactions`: User interaction logs for analytics

**Schema Design**:

```
Schemes Table:
- scheme_id (PK): String (UUID)
- name: String
- description: String (official text)
- deadline: String (ISO 8601 date)
- eligibility_criteria: Map {
    age_min: Number,
    age_max: Number,
    income_max: Number,
    gender: String,
    education_min: String,
    occupation: List<String>,
    geography: Map { state: String, districts: List<String> }
  }
- required_documents: List<String>
- benefits: String
- application_process: String
- source_url: String
- last_updated: String (ISO 8601 timestamp)
- GSI: deadline-index (for urgency queries)
- GSI: geography-index (for location-based queries)

Users Table:
- user_id (PK): String (UUID)
- age: Number
- gender: String
- income: Number
- location: Map { state: String, district: String }
- education: String
- occupation: String
- preferred_language: String
- created_at: String (ISO 8601 timestamp)
- updated_at: String (ISO 8601 timestamp)

SchemeSummaries Table:
- summary_id (PK): String (scheme_id#language)
- scheme_id: String
- language: String
- simplified_description: String
- simplified_benefits: String
- simplified_process: String
- generated_at: String (ISO 8601 timestamp)
- scheme_version: String (for cache invalidation)
- TTL: Number (Unix timestamp for auto-expiration)

Interactions Table:
- interaction_id (PK): String (UUID)
- user_id: String
- scheme_id: String
- interaction_type: String (view, question, voice_input)
- question: String (optional)
- response: String (optional)
- timestamp: String (ISO 8601 timestamp)
- GSI: user_id-index (for user history)
```

### Layer 2: Intelligence Layer

**Purpose**: Provide AI-powered matching, simplification, and voice processing capabilities.

#### Component 2.1: Eligibility Matching Engine

**Algorithm**:

```
function matchEligibleSchemes(userProfile, allSchemes):
  // Phase 1: Rule-based filtering
  eligibleSchemes = []
  
  for each scheme in allSchemes:
    if isEligible(userProfile, scheme.eligibility_criteria):
      eligibleSchemes.add(scheme)
  
  // Phase 2: AI-powered ranking
  rankedSchemes = rankWithAI(userProfile, eligibleSchemes)
  
  // Phase 3: Urgency scoring
  for each scheme in rankedSchemes:
    scheme.urgency_score = calculateUrgency(scheme.deadline)
    scheme.urgency_tag = getUrgencyTag(scheme.urgency_score)
  
  // Phase 4: Sort by urgency then confidence
  return sortBy(rankedSchemes, [urgency_score DESC, confidence_score DESC])

function isEligible(profile, criteria):
  // Check age
  if criteria.age_min and profile.age < criteria.age_min:
    return false
  if criteria.age_max and profile.age > criteria.age_max:
    return false
  
  // Check income
  if criteria.income_max and profile.income > criteria.income_max:
    return false
  
  // Check gender
  if criteria.gender and criteria.gender != "All" and profile.gender != criteria.gender:
    return false
  
  // Check geography
  if criteria.geography.state and profile.location.state != criteria.geography.state:
    return false
  if criteria.geography.districts and profile.location.district not in criteria.geography.districts:
    return false
  
  // Check education (minimum level)
  if criteria.education_min and not meetsEducationLevel(profile.education, criteria.education_min):
    return false
  
  // Check occupation
  if criteria.occupation and profile.occupation not in criteria.occupation:
    return false
  
  return true

function rankWithAI(profile, schemes):
  // Use AWS Bedrock to rank schemes by relevance
  prompt = buildRankingPrompt(profile, schemes)
  response = bedrockClient.invoke(model="anthropic.claude-3-sonnet", prompt=prompt)
  
  // Parse confidence scores from LLM response
  for each scheme in schemes:
    scheme.confidence_score = extractConfidenceScore(response, scheme.scheme_id)
  
  return schemes

function calculateUrgency(deadline):
  daysUntilDeadline = (deadline - today) / (24 * 60 * 60 * 1000)
  
  if daysUntilDeadline <= 7:
    return { score: 100, tag: "Critical" }
  else if daysUntilDeadline <= 30:
    return { score: 50, tag: "High" }
  else:
    return { score: 10, tag: "Normal" }
```

**AWS Bedrock Integration**:
- Model: Claude 3 Sonnet (balance of speed and quality)
- Prompt template includes user profile and scheme summaries
- Returns JSON with confidence scores for each scheme
- Timeout: 10 seconds with retry logic

#### Component 2.2: Scheme Simplification Engine

**Purpose**: Transform complex government language into simple, local-language explanations.

**Algorithm**:

```
function simplifyScheme(schemeId, language):
  // Check cache first
  cacheKey = schemeId + "#" + language
  cachedSummary = dynamoDB.getItem("SchemeSummaries", cacheKey)
  
  if cachedSummary and not isExpired(cachedSummary):
    return cachedSummary
  
  // Fetch verified scheme data
  scheme = dynamoDB.getItem("Schemes", schemeId)
  
  // Build anti-hallucination prompt
  prompt = buildSimplificationPrompt(scheme, language)
  
  // Call LLM
  response = bedrockClient.invoke(
    model="anthropic.claude-3-sonnet",
    prompt=prompt,
    temperature=0.3  // Lower temperature for consistency
  )
  
  // Parse and validate response
  summary = parseSimplificationResponse(response)
  
  if not validateSummary(summary, scheme):
    throw ValidationError("LLM output contains unverified information")
  
  // Cache the result
  dynamoDB.putItem("SchemeSummaries", {
    summary_id: cacheKey,
    scheme_id: schemeId,
    language: language,
    ...summary,
    generated_at: now(),
    scheme_version: scheme.last_updated,
    TTL: now() + 30 days
  })
  
  return summary

function buildSimplificationPrompt(scheme, language):
  return """
  You are a helpful assistant that explains government schemes in simple language.
  
  CRITICAL RULES:
  1. Only use information provided in the scheme data below
  2. Do not add facts, dates, or eligibility criteria not present in the source
  3. Translate and simplify, but never invent
  
  Scheme Data:
  Name: {scheme.name}
  Description: {scheme.description}
  Eligibility: {scheme.eligibility_criteria}
  Benefits: {scheme.benefits}
  Required Documents: {scheme.required_documents}
  Application Process: {scheme.application_process}
  Deadline: {scheme.deadline}
  
  Task: Explain this scheme in simple {language} that a person with basic literacy can understand.
  
  Provide:
  1. simplified_description: What is this scheme about? (2-3 simple sentences)
  2. simplified_benefits: What will I get? (bullet points)
  3. simplified_process: How do I apply? (step-by-step)
  
  Output as JSON.
  """

function validateSummary(summary, originalScheme):
  // Ensure no hallucinated dates
  if containsDate(summary) and not dateInOriginal(summary, originalScheme):
    return false
  
  // Ensure no hallucinated eligibility criteria
  if containsEligibilityCriteria(summary) and not criteriaInOriginal(summary, originalScheme):
    return false
  
  return true
```

#### Component 2.3: Voice Processing System

**Speech-to-Text (Amazon Transcribe)**:

```
function transcribeVoiceInput(audioBlob, language):
  // Upload audio to S3
  audioKey = "voice-inputs/" + generateUUID() + ".wav"
  s3.putObject("vani-setu-temp", audioKey, audioBlob)
  
  // Start transcription job
  jobName = "transcribe-" + generateUUID()
  transcribe.startTranscriptionJob({
    TranscriptionJobName: jobName,
    LanguageCode: mapLanguageCode(language),  // te-IN, hi-IN, en-IN
    MediaFormat: "wav",
    Media: { MediaFileUri: "s3://vani-setu-temp/" + audioKey }
  })
  
  // Poll for completion (or use EventBridge for async)
  result = waitForTranscription(jobName, timeout=30s)
  
  // Clean up
  s3.deleteObject("vani-setu-temp", audioKey)
  
  return result.transcript
```

**Text-to-Speech (Amazon Polly)**:

```
function synthesizeSpeech(text, language):
  // Select appropriate voice
  voiceId = selectVoice(language)  // Aditi (hi-IN), Raveena (en-IN)
  
  // Synthesize speech
  response = polly.synthesizeSpeech({
    Text: text,
    OutputFormat: "mp3",
    VoiceId: voiceId,
    Engine: "neural"  // Higher quality
  })
  
  // Return audio stream
  return response.AudioStream
```

### Layer 3: Application Layer

**Purpose**: Expose business logic through REST APIs using serverless functions.

#### API Endpoints

**1. POST /api/profile**

```
Lambda: createProfileHandler
Input: {
  age: Number,
  gender: String,
  income: Number,
  location: { state: String, district: String },
  education: String,
  occupation: String,
  preferred_language: String
}
Output: {
  user_id: String,
  message: "Profile created successfully"
}
Logic:
  - Validate input fields
  - Generate user_id
  - Store in Users table
  - Return user_id
```

**2. GET /api/eligible-schemes?user_id={id}**

```
Lambda: getEligibleSchemesHandler
Input: user_id (query parameter)
Output: {
  schemes: [
    {
      scheme_id: String,
      name: String,
      brief_description: String,
      deadline: String,
      urgency_tag: String,
      confidence_score: Number,
      days_remaining: Number
    }
  ]
}
Logic:
  - Fetch user profile
  - Fetch all active schemes (deadline > today)
  - Run eligibility matching engine
  - Return sorted results
```

**3. GET /api/scheme-details?scheme_id={id}&language={lang}**

```
Lambda: getSchemeDetailsHandler
Input: scheme_id, language (query parameters)
Output: {
  scheme_id: String,
  name: String,
  simplified_description: String,
  simplified_benefits: String,
  simplified_process: String,
  deadline: String,
  required_documents: List<String>,
  source_url: String
}
Logic:
  - Call simplifyScheme(scheme_id, language)
  - Return cached or newly generated summary
```

**4. POST /api/ask-question**

```
Lambda: askQuestionHandler
Input: {
  user_id: String,
  scheme_id: String,
  question: String,
  language: String
}
Output: {
  answer: String,
  confidence: String  // "high", "medium", "low"
}
Logic:
  - Fetch scheme data
  - Build Q&A prompt with scheme context
  - Call AWS Bedrock with anti-hallucination constraints
  - Log interaction
  - Return answer
```

**5. POST /api/voice-input**

```
Lambda: voiceInputHandler
Input: {
  audio: Base64-encoded audio blob,
  language: String
}
Output: {
  transcript: String
}
Logic:
  - Decode audio
  - Call transcribeVoiceInput()
  - Return transcript
```

**6. POST /api/text-to-speech**

```
Lambda: textToSpeechHandler
Input: {
  text: String,
  language: String
}
Output: {
  audio_url: String  // Pre-signed S3 URL
}
Logic:
  - Call synthesizeSpeech()
  - Upload audio to S3
  - Generate pre-signed URL (expires in 1 hour)
  - Return URL
```

#### Lambda Configuration

- Runtime: Node.js 18.x (for API handlers) and Python 3.11 (for AI/ML logic)
- Memory: 512 MB (standard), 1024 MB (AI-heavy functions)
- Timeout: 30 seconds (API calls), 60 seconds (AI processing)
- Environment Variables: AWS region, DynamoDB table names, S3 bucket names, Bedrock model IDs
- IAM Roles: Least-privilege access to DynamoDB, S3, Bedrock, Transcribe, Polly

### Layer 4: Interface Layer

**Purpose**: Provide an intuitive, multilingual web interface for users.

#### Technology Stack

- **Framework**: React 18 with TypeScript
- **Styling**: Tailwind CSS for responsive design
- **State Management**: React Context API (lightweight for hackathon scope)
- **HTTP Client**: Axios for API calls
- **Audio Recording**: MediaRecorder API
- **Deployment**: S3 + CloudFront for static hosting

#### Screen Designs

**Screen 1: Profile Input**

```
Components:
- LanguageSelector (Telugu, Hindi, English)
- ProfileForm
  - AgeInput (number)
  - GenderSelect (Male, Female, Other)
  - IncomeInput (number with currency)
  - LocationSelect (state dropdown, district dropdown)
  - EducationSelect (No formal education, Primary, Secondary, Graduate, Postgraduate)
  - OccupationInput (text with suggestions)
- SubmitButton

Flow:
1. User selects language (persists to localStorage)
2. User fills form
3. On submit, POST /api/profile
4. Navigate to Eligible Schemes Dashboard
```

**Screen 2: Eligible Schemes Dashboard**

```
Components:
- Header (user info, language selector)
- UrgencyFilter (All, Critical, High, Normal)
- SchemeCard (for each scheme)
  - Scheme name
  - Brief description
  - Urgency badge (color-coded: red=Critical, orange=High, green=Normal)
  - Days remaining
  - Confidence indicator (percentage or stars)
  - "View Details" button

Flow:
1. On mount, GET /api/eligible-schemes?user_id={id}
2. Display schemes sorted by urgency
3. User can filter by urgency tag
4. Click "View Details" navigates to Scheme Detail View
```

**Screen 3: Scheme Detail View**

```
Components:
- BackButton
- SchemeHeader (name, deadline, urgency badge)
- SimplifiedDescription (text)
- SimplifiedBenefits (bullet list)
- SimplifiedProcess (numbered steps)
- RequiredDocuments (checklist)
- VoiceToggle (play audio version)
- AskAISection
  - QuestionInput (text or voice)
  - VoiceRecordButton
  - SubmitButton
  - AnswerDisplay (text with voice playback option)

Flow:
1. On mount, GET /api/scheme-details?scheme_id={id}&language={lang}
2. Display simplified content
3. If user clicks voice toggle:
   - POST /api/text-to-speech with full content
   - Play returned audio
4. If user asks question:
   - POST /api/ask-question
   - Display answer with voice option
```

**Screen 4: Voice Interaction**

```
Components:
- VoiceRecorder
  - Record button (hold to record)
  - Waveform visualization
  - Stop button
- TranscriptDisplay
- ProcessingIndicator

Flow:
1. User holds record button
2. Capture audio using MediaRecorder API
3. On release, POST /api/voice-input
4. Display transcript
5. Use transcript as input for question or search
```

#### Responsive Design

- Mobile-first approach (most users on smartphones)
- Large touch targets (minimum 44x44px)
- High contrast for outdoor visibility
- Simplified navigation (max 2 levels deep)

## Data Models

### User Profile Model

```typescript
interface UserProfile {
  user_id: string;
  age: number;
  gender: "Male" | "Female" | "Other";
  income: number;  // Annual income in INR
  location: {
    state: string;
    district: string;
  };
  education: "None" | "Primary" | "Secondary" | "Graduate" | "Postgraduate";
  occupation: string;
  preferred_language: "te" | "hi" | "en";
  created_at: string;  // ISO 8601
  updated_at: string;  // ISO 8601
}
```

### Scheme Model

```typescript
interface Scheme {
  scheme_id: string;
  name: string;
  description: string;  // Official description
  deadline: string;  // ISO 8601 date
  eligibility_criteria: {
    age_min?: number;
    age_max?: number;
    income_max?: number;
    gender?: "Male" | "Female" | "All";
    education_min?: string;
    occupation?: string[];
    geography: {
      state?: string;
      districts?: string[];
    };
  };
  required_documents: string[];
  benefits: string;
  application_process: string;
  source_url: string;
  last_updated: string;  // ISO 8601
}
```

### Eligible Scheme Result Model

```typescript
interface EligibleScheme {
  scheme_id: string;
  name: string;
  brief_description: string;
  deadline: string;
  urgency_tag: "Critical" | "High" | "Normal";
  urgency_score: number;
  confidence_score: number;  // 0-100
  days_remaining: number;
}
```

### Scheme Summary Model

```typescript
interface SchemeSummary {
  summary_id: string;  // scheme_id#language
  scheme_id: string;
  language: "te" | "hi" | "en";
  simplified_description: string;
  simplified_benefits: string;
  simplified_process: string;
  generated_at: string;
  scheme_version: string;
}
```

### Interaction Model

```typescript
interface Interaction {
  interaction_id: string;
  user_id: string;
  scheme_id: string;
  interaction_type: "view" | "question" | "voice_input";
  question?: string;
  response?: string;
  timestamp: string;
}
```


## Correctness Properties

A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.

### Property 1: User Profile Completeness

*For any* valid user profile, it must contain all required fields: age, gender, income, location (state and district), education, and occupation.

**Validates: Requirements 1.1**

### Property 2: Profile Validation Rejects Incomplete Data

*For any* user profile submission with one or more missing required fields, the validation function must reject it and return a specific error message indicating which fields are missing.

**Validates: Requirements 1.2, 1.5**

### Property 3: Profile Storage Round-Trip

*For any* valid user profile, storing it in the Users table and then retrieving it by user_id must return an equivalent profile with all fields preserved.

**Validates: Requirements 1.3**

### Property 4: Profile Updates Preserve Interaction History

*For any* user with existing interactions, updating their profile must not change the count or content of their interaction history in the Interactions table.

**Validates: Requirements 1.4**

### Property 5: Scheme Data Completeness

*For any* scheme record in the Scheme_Database, it must contain all required fields: scheme_id, name, description, deadline, eligibility_criteria, required_documents, benefits, application_process, and source_url.

**Validates: Requirements 2.2**

### Property 6: Cache Invalidation on Scheme Update

*For any* scheme with cached summaries, updating the scheme data must invalidate all cached summaries for that scheme across all languages (either by deletion or marking as stale).

**Validates: Requirements 2.4, 11.4**

### Property 7: Scheme Version History

*For any* scheme update operation, the system must create a new version entry such that the version count increases by exactly one.

**Validates: Requirements 2.5**

### Property 8: Eligibility Filtering Correctness

*For any* user profile and set of schemes, the eligibility matching engine must return only schemes where the user meets all hard eligibility criteria (age range, income limit, gender, geography, education, occupation).

**Validates: Requirements 3.1, 3.4**

### Property 9: Confidence Score Assignment

*For any* matched scheme returned by the eligibility engine, it must have a confidence_score field with a value between 0 and 100 (inclusive).

**Validates: Requirements 3.3**

### Property 10: Urgency Score Calculation

*For any* scheme with a deadline, the urgency score must be correctly calculated: 100 for deadlines within 7 days, 50 for deadlines within 30 days, and 10 for deadlines beyond 30 days.

**Validates: Requirements 4.1**

### Property 11: Urgency Tag Assignment

*For any* scheme, the urgency tag must match the deadline: "Critical" for deadlines within 7 days, "High" for deadlines within 30 days, and "Normal" for deadlines beyond 30 days.

**Validates: Requirements 4.2**

### Property 12: Scheme Sorting Priority

*For any* list of eligible schemes, they must be sorted first by urgency_score (descending), then by confidence_score (descending) as a tiebreaker.

**Validates: Requirements 4.3**

### Property 13: Expired Scheme Exclusion

*For any* scheme with a deadline in the past (before today), it must not appear in the eligible schemes results.

**Validates: Requirements 4.5**

### Property 14: Simplified Output Language Match

*For any* scheme simplification request with a specified language, the generated summary must be in the requested language (Telugu, Hindi, or English).

**Validates: Requirements 5.1**

### Property 15: Anti-Hallucination in Simplification

*For any* simplified scheme summary, all factual information (deadlines, eligibility criteria, benefits, required documents) must be present in the original scheme data from the Scheme_Database. The summary must not contain dates, numbers, or criteria not found in the source.

**Validates: Requirements 5.4, 10.1, 10.2, 10.4**

### Property 16: Summary Caching Round-Trip

*For any* scheme and language combination, generating a simplified summary must result in that summary being stored in the SchemeSummaries table with a composite key of scheme_id#language.

**Validates: Requirements 5.5, 11.1**

### Property 17: Cache Hit Avoids LLM Call

*For any* scheme and language combination with an existing valid cached summary, requesting the summary must return the cached version without invoking the LLM API (verifiable through API call logging or mocking).

**Validates: Requirements 5.6, 11.2**

### Property 18: Voice Transcription Produces Text

*For any* valid audio input in a supported language (Telugu, Hindi, English), the voice processing system must produce a non-empty text transcript.

**Validates: Requirements 6.1**

### Property 19: Text-to-Speech Produces Audio

*For any* non-empty text input in a supported language, the voice processing system must produce an audio output (file or stream).

**Validates: Requirements 6.3**

### Property 20: Voice Processing Fallback

*For any* voice processing operation that fails (transcription or synthesis), the system must return a user-friendly error message and allow text-only interaction to continue.

**Validates: Requirements 6.5**

### Property 21: Q&A Retrieves Correct Scheme

*For any* question about a specific scheme_id, the Q&A system must retrieve the scheme data for that exact scheme_id from the Scheme_Database before generating an answer.

**Validates: Requirements 7.1**

### Property 22: Anti-Hallucination in Q&A

*For any* answer generated by the Q&A system, all factual information must be present in the retrieved scheme data. The answer must not contain dates, eligibility criteria, or benefits not found in the source scheme.

**Validates: Requirements 7.2, 10.1, 10.2**

### Property 23: Unanswerable Question Handling

*For any* question that cannot be answered using information in the scheme data (e.g., asking about information not present), the system must respond with "I don't have that information" or equivalent, rather than generating speculative content.

**Validates: Requirements 7.4**

### Property 24: Interaction Logging

*For any* user interaction (viewing a scheme, asking a question, using voice input), an entry must be created in the Interactions table with the correct interaction_type, user_id, scheme_id, and timestamp.

**Validates: Requirements 7.5**

### Property 25: API Response Schema Conformance

*For any* API endpoint (eligible-schemes, scheme-details, ask-question, voice-input, text-to-speech), the response must conform to its defined schema with all required fields present and correctly typed.

**Validates: Requirements 8.2, 8.3, 8.4, 8.5, 8.6**

### Property 26: API Error Status Codes

*For any* API request that fails due to validation errors, missing resources, or server errors, the response must include an appropriate HTTP status code (400 for client errors, 404 for not found, 500 for server errors) and a descriptive error message.

**Validates: Requirements 8.7**

### Property 27: Language Selection Persistence

*For any* user who selects a language in the interface, all subsequent content (scheme summaries, Q&A responses, UI text) must be displayed in that selected language until changed.

**Validates: Requirements 9.6**

### Property 28: Hallucination Validation Rejection

*For any* LLM output that contains information not present in the source scheme data (detected by validation), the system must reject the output and either retry the LLM call or return an error rather than presenting unverified information to the user.

**Validates: Requirements 10.4, 10.5**

### Property 29: Cache Expiration Based on Updates

*For any* cached scheme summary, the TTL (time-to-live) must be set based on the scheme's last_updated timestamp, ensuring that summaries expire when the underlying scheme data changes.

**Validates: Requirements 11.3**

### Property 30: Cache Hit Rate Logging

*For any* scheme summary request, the system must log whether it was a cache hit or miss, enabling monitoring of cache effectiveness.

**Validates: Requirements 11.5**

### Property 31: Service Limit Warning Logging

*For any* AWS service operation that approaches service limits (e.g., DynamoDB throttling, Lambda concurrency), the system must log a warning message to CloudWatch.

**Validates: Requirements 12.5**

### Property 32: PII Anonymization in Logs

*For any* interaction log entry, personally identifiable information (name, exact location beyond district level, specific income values) must be anonymized or removed before storage.

**Validates: Requirements 13.4**

### Property 33: Dashboard Data Anonymization

*For any* aggregated data displayed in the Community Risk Dashboard, individual user identifiers (user_id, names, exact locations) must not be present in the output.

**Validates: Requirements 14.1, 14.4**

### Property 34: Application Rate Calculation

*For any* region in the Community Risk Dashboard, the displayed application rate must equal the number of users who viewed schemes divided by the total number of eligible users in that region.

**Validates: Requirements 14.2**

### Property 35: Low Awareness Scheme Identification

*For any* scheme in the Community Risk Dashboard, it must be tagged as "low awareness" if its view rate is below a defined threshold (e.g., less than 10% of eligible users have viewed it).

**Validates: Requirements 14.3**

### Property 36: Service Failure Error Messages

*For any* AWS service failure (DynamoDB unavailable, Bedrock timeout, Transcribe error), the system must return a user-friendly error message that doesn't expose technical details.

**Validates: Requirements 15.1**

### Property 37: LLM Retry Logic

*For any* LLM API call that fails, the system must retry up to 3 times with exponential backoff (e.g., 1s, 2s, 4s delays) before giving up.

**Validates: Requirements 15.2**

### Property 38: Fallback to Cache on Retry Exhaustion

*For any* LLM operation where all retries are exhausted, if a cached result exists (even if slightly stale), the system must return the cached result rather than failing completely.

**Validates: Requirements 15.3**

### Property 39: Error Logging to CloudWatch

*For any* error that occurs in the system (validation errors, service failures, LLM errors), an entry must be logged to AWS CloudWatch with appropriate severity level and context.

**Validates: Requirements 15.4**

### Property 40: Graceful Degradation

*For any* critical component failure (e.g., LLM service down), non-dependent features must continue to function (e.g., if simplification fails, raw scheme data can still be displayed; if voice fails, text interaction continues).

**Validates: Requirements 15.5**

## Error Handling

### Error Categories

1. **Validation Errors**: Invalid user input, missing required fields
   - HTTP 400 Bad Request
   - Return specific field-level error messages
   - Example: "Age must be between 0 and 120"

2. **Resource Not Found**: Requested scheme or user doesn't exist
   - HTTP 404 Not Found
   - Return helpful message suggesting alternatives
   - Example: "Scheme not found. It may have expired or been removed."

3. **Service Failures**: AWS service unavailable or timeout
   - HTTP 503 Service Unavailable
   - Return user-friendly message without technical details
   - Log full error details to CloudWatch
   - Example: "Service temporarily unavailable. Please try again in a moment."

4. **LLM Failures**: Bedrock API errors, hallucination detection
   - Retry up to 3 times with exponential backoff
   - Fall back to cached data if available
   - If no cache, return error with option to view raw data
   - Log all LLM failures for monitoring

5. **Rate Limiting**: Too many requests from a user or system-wide
   - HTTP 429 Too Many Requests
   - Return retry-after header
   - Implement exponential backoff on client side

### Error Response Format

All API errors follow a consistent JSON structure:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "User-friendly error message",
    "details": {
      "field": "age",
      "reason": "Must be between 0 and 120"
    },
    "timestamp": "2024-01-15T10:30:00Z",
    "request_id": "uuid-for-tracking"
  }
}
```

### Retry Strategy

- **Transient Errors**: Retry with exponential backoff (1s, 2s, 4s)
- **Permanent Errors**: Don't retry (validation errors, not found)
- **Timeout Errors**: Retry with increased timeout
- **Rate Limit Errors**: Retry after specified delay

### Fallback Mechanisms

1. **LLM Simplification Failure**: Display raw scheme description with apology message
2. **Voice Processing Failure**: Fall back to text-only interaction
3. **Cache Failure**: Fetch from source database
4. **Database Failure**: Return cached data if available, otherwise error

### Monitoring and Alerting

- Log all errors to CloudWatch with structured logging
- Set up CloudWatch alarms for:
  - Error rate > 5% of requests
  - LLM failure rate > 10%
  - API latency > 3 seconds (p95)
  - Cache miss rate > 50%
- Send alerts to SNS topic for immediate response

## Testing Strategy

### Dual Testing Approach

The Vani-Setu platform requires both unit testing and property-based testing for comprehensive coverage:

- **Unit Tests**: Verify specific examples, edge cases, and integration points
- **Property Tests**: Verify universal properties across all inputs using randomized testing

Both approaches are complementary and necessary. Unit tests catch concrete bugs in specific scenarios, while property tests verify general correctness across a wide input space.

### Property-Based Testing

**Framework**: Use `fast-check` for JavaScript/TypeScript and `hypothesis` for Python

**Configuration**:
- Minimum 100 iterations per property test (due to randomization)
- Each test must reference its design document property
- Tag format: `Feature: vani-setu, Property {number}: {property_text}`

**Example Property Test** (TypeScript with fast-check):

```typescript
import fc from 'fast-check';

// Feature: vani-setu, Property 8: Eligibility Filtering Correctness
test('eligibility matching returns only eligible schemes', () => {
  fc.assert(
    fc.property(
      fc.record({
        age: fc.integer({ min: 0, max: 120 }),
        gender: fc.constantFrom('Male', 'Female', 'Other'),
        income: fc.integer({ min: 0, max: 10000000 }),
        location: fc.record({
          state: fc.string(),
          district: fc.string()
        }),
        education: fc.constantFrom('None', 'Primary', 'Secondary', 'Graduate', 'Postgraduate'),
        occupation: fc.string()
      }),
      fc.array(fc.record({
        scheme_id: fc.uuid(),
        eligibility_criteria: fc.record({
          age_min: fc.option(fc.integer({ min: 0, max: 120 })),
          age_max: fc.option(fc.integer({ min: 0, max: 120 })),
          income_max: fc.option(fc.integer({ min: 0, max: 10000000 })),
          gender: fc.option(fc.constantFrom('Male', 'Female', 'All')),
          // ... other criteria
        })
      })),
      (userProfile, schemes) => {
        const eligibleSchemes = matchEligibleSchemes(userProfile, schemes);
        
        // All returned schemes must meet eligibility criteria
        eligibleSchemes.forEach(scheme => {
          expect(isEligible(userProfile, scheme.eligibility_criteria)).toBe(true);
        });
      }
    ),
    { numRuns: 100 }
  );
});
```

**Example Property Test** (Python with hypothesis):

```python
from hypothesis import given, strategies as st

# Feature: vani-setu, Property 15: Anti-Hallucination in Simplification
@given(
    scheme=st.fixed_dictionaries({
        'scheme_id': st.uuids(),
        'name': st.text(min_size=1),
        'description': st.text(min_size=10),
        'deadline': st.datetimes(),
        'eligibility_criteria': st.fixed_dictionaries({
            'age_min': st.integers(min_value=0, max_value=120),
            'income_max': st.integers(min_value=0, max_value=10000000)
        })
    }),
    language=st.sampled_from(['te', 'hi', 'en'])
)
def test_simplification_no_hallucination(scheme, language):
    summary = simplify_scheme(scheme['scheme_id'], language)
    
    # Extract all dates from summary
    summary_dates = extract_dates(summary['simplified_description'])
    
    # All dates in summary must be in original scheme
    for date in summary_dates:
        assert date_in_scheme(date, scheme), f"Hallucinated date: {date}"
    
    # Extract all numbers from summary
    summary_numbers = extract_numbers(summary['simplified_description'])
    
    # All numbers must be in original scheme
    for number in summary_numbers:
        assert number_in_scheme(number, scheme), f"Hallucinated number: {number}"
```

### Unit Testing

**Framework**: Jest for JavaScript/TypeScript, pytest for Python

**Focus Areas**:

1. **Specific Examples**:
   - Test profile creation with valid data
   - Test eligibility matching with known user-scheme pairs
   - Test urgency tagging with specific deadline dates

2. **Edge Cases**:
   - Empty scheme list (no matches)
   - Deadline exactly 7 days away (boundary)
   - User profile with missing optional fields
   - Schemes with "All" gender criteria
   - Audio files in unsupported formats

3. **Integration Points**:
   - DynamoDB read/write operations
   - AWS Bedrock API calls (with mocking)
   - Amazon Transcribe integration
   - Amazon Polly integration
   - API Gateway request/response handling

4. **Error Conditions**:
   - Invalid user profile data
   - Expired schemes
   - LLM API failures
   - Database connection failures
   - Voice processing errors

**Example Unit Test**:

```typescript
describe('Urgency Tagging', () => {
  test('scheme with deadline in 5 days gets Critical tag', () => {
    const scheme = {
      scheme_id: '123',
      deadline: addDays(new Date(), 5).toISOString()
    };
    
    const result = calculateUrgency(scheme.deadline);
    
    expect(result.tag).toBe('Critical');
    expect(result.score).toBe(100);
  });
  
  test('scheme with deadline in 20 days gets High tag', () => {
    const scheme = {
      scheme_id: '456',
      deadline: addDays(new Date(), 20).toISOString()
    };
    
    const result = calculateUrgency(scheme.deadline);
    
    expect(result.tag).toBe('High');
    expect(result.score).toBe(50);
  });
});
```

### Integration Testing

**Scope**: Test end-to-end flows through multiple components

**Key Flows**:

1. **Profile Creation to Scheme Matching**:
   - Create user profile → Fetch eligible schemes → Verify correct matches

2. **Scheme Simplification with Caching**:
   - Request scheme details → Verify LLM called → Request again → Verify cache hit

3. **Voice Q&A Flow**:
   - Record voice question → Transcribe → Generate answer → Synthesize speech

4. **Error Recovery**:
   - Simulate LLM failure → Verify retry logic → Verify fallback to cache

**Example Integration Test**:

```typescript
describe('End-to-End Scheme Matching', () => {
  test('user profile matches correct schemes with urgency', async () => {
    // Create test user
    const userId = await createProfile({
      age: 25,
      gender: 'Female',
      income: 300000,
      location: { state: 'Telangana', district: 'Hyderabad' },
      education: 'Graduate',
      occupation: 'Student',
      preferred_language: 'te'
    });
    
    // Fetch eligible schemes
    const response = await fetch(`/api/eligible-schemes?user_id=${userId}`);
    const data = await response.json();
    
    // Verify response structure
    expect(data.schemes).toBeInstanceOf(Array);
    expect(data.schemes.length).toBeGreaterThan(0);
    
    // Verify all schemes have required fields
    data.schemes.forEach(scheme => {
      expect(scheme).toHaveProperty('scheme_id');
      expect(scheme).toHaveProperty('urgency_tag');
      expect(scheme).toHaveProperty('confidence_score');
      expect(scheme.confidence_score).toBeGreaterThanOrEqual(0);
      expect(scheme.confidence_score).toBeLessThanOrEqual(100);
    });
    
    // Verify sorting (urgency first, then confidence)
    for (let i = 0; i < data.schemes.length - 1; i++) {
      const current = data.schemes[i];
      const next = data.schemes[i + 1];
      
      if (current.urgency_score === next.urgency_score) {
        expect(current.confidence_score).toBeGreaterThanOrEqual(next.confidence_score);
      } else {
        expect(current.urgency_score).toBeGreaterThan(next.urgency_score);
      }
    }
  });
});
```

### Test Coverage Goals

- **Unit Test Coverage**: Minimum 80% code coverage
- **Property Test Coverage**: All 40 correctness properties implemented
- **Integration Test Coverage**: All critical user flows (6 flows minimum)
- **Edge Case Coverage**: All identified edge cases from requirements

### Continuous Testing

- Run unit tests on every commit (pre-commit hook)
- Run property tests on every pull request
- Run integration tests before deployment
- Monitor test execution time (keep under 5 minutes for fast feedback)

### Test Data Management

- Use factories for generating test data (user profiles, schemes)
- Maintain a seed dataset of realistic schemes for testing
- Use DynamoDB Local for local testing
- Mock AWS services (Bedrock, Transcribe, Polly) in unit tests
- Use real AWS services in integration tests (separate test account)

### Hackathon Testing Scope

For the hackathon prototype, prioritize:

1. **Core Property Tests**: Properties 8, 10, 11, 12, 13, 15, 22 (eligibility, urgency, anti-hallucination)
2. **Critical Unit Tests**: Profile validation, eligibility matching, urgency calculation
3. **One Integration Test**: End-to-end profile to scheme matching flow
4. **Manual Testing**: UI flows, voice interaction, multilingual support

This focused approach demonstrates the testing strategy while keeping implementation time reasonable for a hackathon.
