# Requirements Document: Vani-Setu - AI Opportunity Intelligence Platform

## Introduction

Vani-Setu is an AI-powered platform designed to bridge the gap between citizens and government welfare schemes. The platform matches users to relevant schemes, explains them in simple local language (text and voice), prioritizes by urgency, and prevents missed deadlines. The system uses a serverless AWS architecture with AI capabilities for language processing while maintaining strict data integrity through verified scheme databases.

## Glossary

- **Vani_Setu_Platform**: The complete AI Opportunity Intelligence Platform system
- **Scheme_Database**: The verified repository of government schemes stored in S3 and DynamoDB
- **Eligibility_Matching_Engine**: The rule-based and AI-powered system that matches users to schemes
- **Scheme_Simplification_Engine**: The LLM-based system that translates complex scheme language into simple local language
- **Voice_Processing_System**: The combined speech-to-text and text-to-speech system using AWS services
- **User_Profile**: The collection of user demographic and socioeconomic data
- **Eligibility_Criteria**: The set of rules determining if a user qualifies for a scheme
- **Urgency_Score**: A calculated metric indicating how soon a scheme deadline approaches
- **Confidence_Score**: A metric indicating how well a user matches a scheme's eligibility criteria
- **Scheme_Summary**: A cached, simplified explanation of a scheme in local language
- **Anti_Hallucination_Layer**: The architectural pattern ensuring LLMs only transform verified data

## Requirements

### Requirement 1: User Profile Management

**User Story:** As a citizen, I want to provide my demographic and socioeconomic information, so that the system can match me with relevant government schemes.

#### Acceptance Criteria

1. THE User_Profile SHALL capture age, gender, income level, location (state/district), education level, and occupation
2. WHEN a user submits profile information, THE Vani_Setu_Platform SHALL validate all required fields are present
3. WHEN profile data is validated, THE Vani_Setu_Platform SHALL store it in the Users DynamoDB table
4. THE Vani_Setu_Platform SHALL support profile updates without losing historical interaction data
5. WHEN invalid data is provided, THE Vani_Setu_Platform SHALL return specific validation error messages

### Requirement 2: Government Scheme Data Storage

**User Story:** As a system administrator, I want to maintain a verified database of government schemes, so that users receive accurate and trustworthy information.

#### Acceptance Criteria

1. THE Scheme_Database SHALL store scheme data in both S3 (for PDF documents and JSON files) and DynamoDB (for structured queryable data)
2. THE Scheme_Database SHALL include deadline dates, eligibility criteria, required documents, geographic restrictions, and demographic requirements for each scheme
3. THE Vani_Setu_Platform SHALL NOT generate scheme factual data using LLMs
4. WHEN scheme data is updated, THE Vani_Setu_Platform SHALL invalidate related cached summaries
5. THE Scheme_Database SHALL maintain version history for scheme updates

### Requirement 3: Eligibility Matching

**User Story:** As a citizen, I want to see which government schemes I qualify for, so that I can apply to relevant opportunities.

#### Acceptance Criteria

1. WHEN a user profile is provided, THE Eligibility_Matching_Engine SHALL filter schemes using rule-based criteria matching
2. WHEN rule-based filtering is complete, THE Eligibility_Matching_Engine SHALL rank matching schemes using AWS Bedrock AI
3. THE Eligibility_Matching_Engine SHALL assign a Confidence_Score to each matched scheme
4. THE Eligibility_Matching_Engine SHALL return only schemes where the user meets minimum eligibility thresholds
5. WHEN no schemes match, THE Vani_Setu_Platform SHALL return an empty list with a helpful message

### Requirement 4: Deadline Urgency Prioritization

**User Story:** As a citizen, I want to see urgent schemes first, so that I don't miss application deadlines.

#### Acceptance Criteria

1. WHEN displaying eligible schemes, THE Vani_Setu_Platform SHALL calculate an Urgency_Score based on days until deadline
2. THE Vani_Setu_Platform SHALL tag schemes as "Critical" (within 7 days), "High" (within 30 days), or "Normal" (beyond 30 days)
3. WHEN sorting schemes, THE Vani_Setu_Platform SHALL prioritize by Urgency_Score first, then by Confidence_Score
4. THE Vani_Setu_Platform SHALL display the deadline date prominently for each scheme
5. WHEN a deadline has passed, THE Vani_Setu_Platform SHALL exclude that scheme from results

### Requirement 5: Scheme Simplification and Translation

**User Story:** As a citizen who speaks Telugu, I want scheme information explained in simple Telugu, so that I can understand complex government language.

#### Acceptance Criteria

1. WHEN a user requests scheme details, THE Scheme_Simplification_Engine SHALL generate simplified explanations in the user's preferred language
2. THE Scheme_Simplification_Engine SHALL support Telugu, Hindi, and English languages
3. THE Scheme_Simplification_Engine SHALL use AWS Bedrock LLM to transform complex official language into simple explanations
4. THE Scheme_Simplification_Engine SHALL only transform verified scheme data from the Scheme_Database
5. WHEN a Scheme_Summary is generated, THE Vani_Setu_Platform SHALL cache it in the SchemeSummaries DynamoDB table
6. WHEN a cached summary exists for the requested language, THE Vani_Setu_Platform SHALL return it without calling the LLM

### Requirement 6: Voice Interaction

**User Story:** As a citizen with limited literacy, I want to interact with the platform using voice, so that I can access scheme information without reading.

#### Acceptance Criteria

1. WHEN a user provides voice input, THE Voice_Processing_System SHALL transcribe it to text using Amazon Transcribe
2. THE Voice_Processing_System SHALL support Telugu, Hindi, and English voice input
3. WHEN text output is generated, THE Voice_Processing_System SHALL convert it to speech using Amazon Polly
4. THE Voice_Processing_System SHALL use natural-sounding voices appropriate for each language
5. WHEN voice processing fails, THE Vani_Setu_Platform SHALL fall back to text-only interaction with an error message

### Requirement 7: Interactive Q&A

**User Story:** As a citizen, I want to ask follow-up questions about schemes, so that I can clarify my doubts before applying.

#### Acceptance Criteria

1. WHEN a user asks a question about a specific scheme, THE Vani_Setu_Platform SHALL retrieve the scheme data from the Scheme_Database
2. THE Vani_Setu_Platform SHALL use AWS Bedrock LLM to generate answers based only on verified scheme data
3. THE Vani_Setu_Platform SHALL include the scheme context in the LLM prompt to prevent hallucination
4. WHEN a question cannot be answered from scheme data, THE Vani_Setu_Platform SHALL respond with "I don't have that information" rather than guessing
5. THE Vani_Setu_Platform SHALL log all interactions in the Interactions DynamoDB table

### Requirement 8: API Layer

**User Story:** As a frontend developer, I want well-defined REST APIs, so that I can build the user interface efficiently.

#### Acceptance Criteria

1. THE Vani_Setu_Platform SHALL expose a create-profile API endpoint via AWS API Gateway
2. THE Vani_Setu_Platform SHALL expose an eligible-schemes API endpoint that returns matched schemes with urgency tags
3. THE Vani_Setu_Platform SHALL expose a scheme-details API endpoint that returns simplified scheme information
4. THE Vani_Setu_Platform SHALL expose an ask-question API endpoint for interactive Q&A
5. THE Vani_Setu_Platform SHALL expose a voice-input API endpoint for speech-to-text processing
6. THE Vani_Setu_Platform SHALL expose a text-to-speech API endpoint for voice output generation
7. WHEN an API request fails, THE Vani_Setu_Platform SHALL return appropriate HTTP status codes and error messages
8. THE Vani_Setu_Platform SHALL implement all API endpoints using AWS Lambda functions

### Requirement 9: Web Interface

**User Story:** As a citizen, I want an intuitive web interface, so that I can easily navigate and use the platform.

#### Acceptance Criteria

1. THE Vani_Setu_Platform SHALL provide a Profile Input screen for collecting user information
2. THE Vani_Setu_Platform SHALL provide an Eligible Schemes Dashboard displaying matched schemes with urgency indicators
3. THE Vani_Setu_Platform SHALL provide a Scheme Detail View showing simplified explanations with text and voice options
4. THE Vani_Setu_Platform SHALL provide an Ask AI interface for follow-up questions
5. WHEN displaying schemes, THE Vani_Setu_Platform SHALL use visual urgency indicators (colors/badges)
6. THE Vani_Setu_Platform SHALL support language selection for the entire interface
7. THE Vani_Setu_Platform SHALL be responsive and work on mobile devices

### Requirement 10: Anti-Hallucination Architecture

**User Story:** As a system architect, I want to prevent AI hallucination, so that users receive only verified information.

#### Acceptance Criteria

1. THE Anti_Hallucination_Layer SHALL ensure LLMs only transform or summarize data from the Scheme_Database
2. THE Anti_Hallucination_Layer SHALL never allow LLMs to generate scheme facts, eligibility criteria, or deadlines
3. WHEN calling LLMs, THE Vani_Setu_Platform SHALL include verified scheme data in the prompt context
4. THE Vani_Setu_Platform SHALL validate LLM outputs do not contain information absent from source data
5. WHEN LLM output cannot be verified, THE Vani_Setu_Platform SHALL reject it and retry or return an error

### Requirement 11: Performance and Caching

**User Story:** As a platform operator, I want to minimize LLM API costs, so that the platform remains economically sustainable.

#### Acceptance Criteria

1. WHEN a Scheme_Summary is generated for a language, THE Vani_Setu_Platform SHALL cache it in DynamoDB
2. WHEN a cached summary exists, THE Vani_Setu_Platform SHALL return it within 200ms without calling the LLM
3. THE Vani_Setu_Platform SHALL set cache expiration based on scheme update timestamps
4. WHEN scheme data is updated, THE Vani_Setu_Platform SHALL invalidate all related cached summaries
5. THE Vani_Setu_Platform SHALL log cache hit rates for monitoring

### Requirement 12: Scalability

**User Story:** As a platform operator, I want the system to handle varying loads, so that it remains responsive during high-traffic periods.

#### Acceptance Criteria

1. THE Vani_Setu_Platform SHALL use AWS Lambda for automatic scaling of compute resources
2. THE Vani_Setu_Platform SHALL use DynamoDB with on-demand capacity mode for automatic database scaling
3. WHEN concurrent requests increase, THE Vani_Setu_Platform SHALL maintain response times under 3 seconds for API calls
4. THE Vani_Setu_Platform SHALL handle at least 100 concurrent users without degradation
5. WHEN AWS service limits are approached, THE Vani_Setu_Platform SHALL log warnings

### Requirement 13: Data Privacy and Security

**User Story:** As a citizen, I want my personal information protected, so that my privacy is maintained.

#### Acceptance Criteria

1. THE Vani_Setu_Platform SHALL encrypt user profile data at rest in DynamoDB
2. THE Vani_Setu_Platform SHALL encrypt data in transit using HTTPS/TLS
3. THE Vani_Setu_Platform SHALL not share user data with third parties
4. WHEN storing interaction logs, THE Vani_Setu_Platform SHALL anonymize personally identifiable information
5. THE Vani_Setu_Platform SHALL implement API authentication using AWS IAM or API keys

### Requirement 14: Community Risk Dashboard (Optional)

**User Story:** As a policy maker, I want to see aggregate application patterns, so that I can identify underserved communities.

#### Acceptance Criteria

1. WHERE the Community Risk Dashboard is enabled, THE Vani_Setu_Platform SHALL aggregate anonymized user data by geography
2. WHERE the Community Risk Dashboard is enabled, THE Vani_Setu_Platform SHALL display scheme application rates by region
3. WHERE the Community Risk Dashboard is enabled, THE Vani_Setu_Platform SHALL identify schemes with low awareness
4. WHERE the Community Risk Dashboard is enabled, THE Vani_Setu_Platform SHALL not expose individual user information
5. WHERE the Community Risk Dashboard is enabled, THE Vani_Setu_Platform SHALL update statistics daily

### Requirement 15: Error Handling and Resilience

**User Story:** As a user, I want the platform to handle errors gracefully, so that I can complete my tasks even when issues occur.

#### Acceptance Criteria

1. WHEN an AWS service is unavailable, THE Vani_Setu_Platform SHALL return a user-friendly error message
2. WHEN LLM API calls fail, THE Vani_Setu_Platform SHALL retry up to 3 times with exponential backoff
3. WHEN retries are exhausted, THE Vani_Setu_Platform SHALL fall back to cached data if available
4. THE Vani_Setu_Platform SHALL log all errors to AWS CloudWatch for monitoring
5. WHEN critical errors occur, THE Vani_Setu_Platform SHALL maintain partial functionality rather than complete failure
