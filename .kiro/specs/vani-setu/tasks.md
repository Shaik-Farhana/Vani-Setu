# Implementation Plan: Vani-Setu - AI Opportunity Intelligence Platform

## Overview

This implementation plan breaks down the Vani-Setu platform into discrete, actionable tasks. The approach follows a bottom-up strategy: build data layer first, then intelligence layer, then APIs, and finally the UI. Each task builds on previous work, with property-based tests integrated throughout to catch errors early.

**Technology Stack**:
- Backend: Python 3.11 for AWS Lambda functions
- Frontend: React 18 with TypeScript
- Infrastructure: AWS (DynamoDB, S3, Lambda, API Gateway, Bedrock, Transcribe, Polly)
- Testing: pytest + hypothesis (Python), Jest + fast-check (TypeScript)

## Tasks

- [x] 1. Set up project structure and infrastructure configuration
  - Create directory structure: `/backend`, `/frontend`, `/infrastructure`, `/tests`
  - Set up Python virtual environment and install dependencies (boto3, aws-lambda-powertools, hypothesis, pytest)
  - Set up TypeScript/React project with Vite and install dependencies (react, axios, tailwindcss, fast-check, jest)
  - Create infrastructure-as-code templates (AWS SAM or CDK) for DynamoDB tables, S3 buckets, Lambda functions, API Gateway
  - Configure environment variables for AWS region, table names, bucket names
  - _Requirements: 2.1, 8.1, 8.8, 12.1, 12.2_

- [ ] 2. Implement Data Layer - DynamoDB schemas and operations
  - [x] 2.1 Create DynamoDB table definitions and schema documentation
    - Define Schemes table schema with GSIs for deadline and geography
    - Define Users table schema with partition key on user_id
    - Define SchemeSummaries table schema with composite key (scheme_id#language)
    - Define Interactions table schema with GSI on user_id
    - Document all schemas with TypedDict classes and validation constants
    - _Requirements: 2.1, 2.2_
  
  - [x] 2.2 Implement data access layer for Users table
    - Write Python functions: create_user(), get_user(), update_user()
    - Implement input validation for user profile fields
    - Implement validation error handling with specific field-level messages
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5_
  
  - [ ]* 2.3 Write property tests for user profile operations
    - **Property 1: User Profile Completeness**
    - **Property 2: Profile Validation Rejects Incomplete Data**
    - **Property 3: Profile Storage Round-Trip**
    - **Property 4: Profile Updates Preserve Interaction History**
    - **Validates: Requirements 1.1, 1.2, 1.3, 1.4, 1.5**
  
  - [x] 2.4 Implement data access layer for Schemes table
    - Write Python functions: create_scheme(), get_scheme(), update_scheme(), query_schemes_by_deadline(), query_schemes_by_geography()
    - Implement comprehensive scheme data validation
    - Implement version tracking with last_updated timestamp
    - _Requirements: 2.1, 2.2, 2.4, 2.5_
  
  - [ ]* 2.5 Write property tests for scheme operations
    - **Property 5: Scheme Data Completeness**
    - **Property 6: Cache Invalidation on Scheme Update**
    - **Property 7: Scheme Version History**
    - **Validates: Requirements 2.2, 2.4, 2.5**
  
  - [x] 2.6 Implement data access layer for SchemeSummaries table
    - Write Python functions: cache_summary(), get_cached_summary(), invalidate_cache()
    - Implement TTL-based expiration logic with configurable cache duration
    - Implement cache freshness validation using scheme_version
    - _Requirements: 5.5, 5.6, 11.1, 11.2, 11.3, 11.4_
  
  - [x] 2.7 Implement data access layer for Interactions table
    - Write Python functions: log_interaction(), get_user_interactions()
    - Implement PII anonymization for logs (emails, phone numbers, addresses, income values)
    - Implement GSI query for user interaction history
    - _Requirements: 7.5, 13.4_

- [ ] 3. Implement Intelligence Layer - Eligibility Matching Engine
  - [ ] 3.1 Implement rule-based eligibility filtering
    - Write is_eligible() function that checks age, income, gender, geography, education, occupation
    - Handle optional criteria (None values)
    - Handle "All" gender criteria
    - Handle schemes with no geographic restrictions
    - _Requirements: 3.1, 3.4_
  
  - [ ]* 3.2 Write property test for eligibility filtering
    - **Property 8: Eligibility Filtering Correctness**
    - **Validates: Requirements 3.1, 3.4**
  
  - [ ] 3.3 Implement AI-powered ranking with AWS Bedrock
    - Write rank_with_ai() function that calls Claude 3 Sonnet
    - Build ranking prompt template with user profile and scheme summaries
    - Parse confidence scores from LLM JSON response
    - Implement retry logic with exponential backoff (1s, 2s, 4s)
    - Handle LLM API errors gracefully
    - _Requirements: 3.2, 3.3, 15.2_
  
  - [ ]* 3.4 Write property test for confidence score assignment
    - **Property 9: Confidence Score Assignment**
    - **Validates: Requirements 3.3**
  
  - [ ] 3.5 Implement urgency scoring and tagging
    - Write calculate_urgency() function based on days until deadline
    - Implement urgency tag assignment (Critical: ≤7 days, High: ≤30 days, Normal: >30 days)
    - Calculate urgency scores (Critical: 100, High: 50, Normal: 10)
    - _Requirements: 4.1, 4.2_
  
  - [ ]* 3.6 Write property tests for urgency calculation
    - **Property 10: Urgency Score Calculation**
    - **Property 11: Urgency Tag Assignment**
    - **Validates: Requirements 4.1, 4.2**
  
  - [ ] 3.7 Implement complete eligibility matching pipeline
    - Write match_eligible_schemes() function that orchestrates filtering, ranking, urgency scoring
    - Implement sorting by urgency_score DESC, then confidence_score DESC
    - Filter out expired schemes (deadline < today)
    - Return empty list with helpful message when no schemes match
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 4.3, 4.5_
  
  - [ ]* 3.8 Write property tests for matching pipeline
    - **Property 12: Scheme Sorting Priority**
    - **Property 13: Expired Scheme Exclusion**
    - **Validates: Requirements 4.3, 4.5**

- [ ] 4. Checkpoint - Ensure eligibility matching tests pass
  - Run all property tests for eligibility matching
  - Verify rule-based filtering works correctly with various criteria combinations
  - Verify urgency scoring and sorting logic
  - Test with edge cases (no matches, all expired, boundary dates)
  - Ask the user if questions arise

- [ ] 5. Implement Intelligence Layer - Scheme Simplification Engine
  - [ ] 5.1 Implement LLM simplification with anti-hallucination
    - Write simplify_scheme() function that calls AWS Bedrock
    - Build simplification prompt template with anti-hallucination instructions
    - Include full scheme data as context in prompt
    - Parse simplified_description, simplified_benefits, simplified_process from response
    - Set temperature to 0.3 for consistency
    - _Requirements: 5.1, 5.3, 5.4, 10.1, 10.2, 10.3_
  
  - [ ] 5.2 Implement hallucination validation
    - Write validate_summary() function that checks for dates, numbers, criteria not in source
    - Extract dates and numbers from summary text using regex
    - Compare against original scheme data
    - Reject summaries with unverified information
    - Implement retry logic when validation fails
    - _Requirements: 10.4, 10.5_
  
  - [ ]* 5.3 Write property tests for simplification and anti-hallucination
    - **Property 14: Simplified Output Language Match**
    - **Property 15: Anti-Hallucination in Simplification**
    - **Property 28: Hallucination Validation Rejection**
    - **Validates: Requirements 5.1, 5.4, 10.1, 10.2, 10.4, 10.5**
  
  - [ ] 5.4 Integrate caching with simplification
    - Modify simplify_scheme() to check cache first using get_cached_summary()
    - Store generated summaries using cache_summary() with scheme version
    - Set TTL based on scheme last_updated timestamp
    - Return cached summaries when available and fresh
    - Log cache hits and misses for monitoring
    - _Requirements: 5.5, 5.6, 11.1, 11.2, 11.3_
  
  - [ ]* 5.5 Write property tests for caching behavior
    - **Property 16: Summary Caching Round-Trip**
    - **Property 17: Cache Hit Avoids LLM Call**
    - **Property 29: Cache Expiration Based on Updates**
    - **Property 30: Cache Hit Rate Logging**
    - **Validates: Requirements 5.5, 5.6, 11.1, 11.2, 11.3, 11.5**

- [ ] 6. Implement Intelligence Layer - Voice Processing System
  - [ ] 6.1 Implement speech-to-text with Amazon Transcribe
    - Write transcribe_voice_input() function
    - Upload audio to S3 temporary bucket
    - Start Transcribe job with appropriate language code (te-IN, hi-IN, en-IN)
    - Poll for completion with timeout (30 seconds)
    - Clean up temporary audio files after processing
    - Handle transcription errors gracefully
    - _Requirements: 6.1, 6.2_
  
  - [ ] 6.2 Implement text-to-speech with Amazon Polly
    - Write synthesize_speech() function
    - Select appropriate voice for language (Aditi for Hindi, Raveena for English, appropriate Telugu voice)
    - Use neural engine for higher quality
    - Return audio stream or upload to S3 with pre-signed URL (1 hour expiry)
    - Handle synthesis errors gracefully
    - _Requirements: 6.3, 6.4_
  
  - [ ]* 6.3 Write property tests for voice processing
    - **Property 18: Voice Transcription Produces Text**
    - **Property 19: Text-to-Speech Produces Audio**
    - **Property 20: Voice Processing Fallback**
    - **Validates: Requirements 6.1, 6.3, 6.5**

- [ ] 7. Implement Intelligence Layer - Interactive Q&A
  - [ ] 7.1 Implement Q&A with anti-hallucination
    - Write answer_question() function that retrieves scheme data using get_scheme()
    - Build Q&A prompt with scheme context and anti-hallucination constraints
    - Call AWS Bedrock with full scheme data in prompt
    - Implement "I don't have that information" response for unanswerable questions
    - Log all interactions using log_interaction()
    - Return answer with confidence level (high/medium/low)
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5_
  
  - [ ]* 7.2 Write property tests for Q&A
    - **Property 21: Q&A Retrieves Correct Scheme**
    - **Property 22: Anti-Hallucination in Q&A**
    - **Property 23: Unanswerable Question Handling**
    - **Property 24: Interaction Logging**
    - **Validates: Requirements 7.1, 7.2, 7.4, 7.5**

- [ ] 8. Checkpoint - Ensure intelligence layer tests pass
  - Run all property tests for simplification, voice, and Q&A
  - Verify anti-hallucination validation works correctly
  - Verify caching reduces LLM calls (check logs)
  - Test voice processing with sample audio files
  - Test Q&A with various question types
  - Ask the user if questions arise

- [ ] 9. Implement Application Layer - Lambda API handlers
  - [ ] 9.1 Implement POST /api/profile handler
    - Create create_profile_handler() Lambda function
    - Parse JSON body from API Gateway event
    - Validate input fields (age, gender, income, location, education, occupation, preferred_language)
    - Call create_user() from data layer
    - Return user_id and success message
    - Implement error handling with appropriate HTTP status codes (400, 500)
    - Return consistent error response format
    - _Requirements: 8.1, 8.7, 1.1, 1.2, 1.3, 1.5_
  
  - [ ] 9.2 Implement GET /api/eligible-schemes handler
    - Create get_eligible_schemes_handler() Lambda function
    - Extract user_id from query parameters
    - Fetch user profile using get_user()
    - Fetch all active schemes using query_schemes_by_deadline()
    - Call match_eligible_schemes() from intelligence layer
    - Return sorted schemes with urgency tags, confidence scores, and days_remaining
    - Handle user not found error (404)
    - _Requirements: 8.2, 3.1, 3.2, 3.3, 3.4, 3.5, 4.1, 4.2, 4.3, 4.5_
  
  - [ ] 9.3 Implement GET /api/scheme-details handler
    - Create get_scheme_details_handler() Lambda function
    - Extract scheme_id and language from query parameters
    - Call simplify_scheme() from intelligence layer
    - Return simplified summary with all required fields
    - Handle scheme not found error (404)
    - Log scheme view interaction
    - _Requirements: 8.3, 5.1, 5.2, 5.3, 5.4, 5.5, 5.6_
  
  - [ ] 9.4 Implement POST /api/ask-question handler
    - Create ask_question_handler() Lambda function
    - Parse JSON body (user_id, scheme_id, question, language)
    - Call answer_question() from intelligence layer
    - Return answer with confidence level
    - Log question interaction
    - Handle errors gracefully
    - _Requirements: 8.4, 7.1, 7.2, 7.3, 7.4, 7.5_
  
  - [ ] 9.5 Implement POST /api/voice-input handler
    - Create voice_input_handler() Lambda function
    - Parse JSON body (audio as base64, language)
    - Decode audio blob
    - Call transcribe_voice_input() from intelligence layer
    - Return transcript
    - Handle transcription errors with fallback message
    - _Requirements: 8.5, 6.1, 6.2_
  
  - [ ] 9.6 Implement POST /api/text-to-speech handler
    - Create text_to_speech_handler() Lambda function
    - Parse JSON body (text, language)
    - Call synthesize_speech() from intelligence layer
    - Upload audio to S3 and generate pre-signed URL (1 hour expiry)
    - Return audio URL
    - Handle synthesis errors gracefully
    - _Requirements: 8.6, 6.3, 6.4_
  
  - [ ]* 9.7 Write property tests for API handlers
    - **Property 25: API Response Schema Conformance**
    - **Property 26: API Error Status Codes**
    - **Validates: Requirements 8.2, 8.3, 8.4, 8.5, 8.6, 8.7**

- [ ] 10. Implement error handling and resilience
  - [ ] 10.1 Implement centralized error handling
    - Create error response formatter with consistent JSON structure
    - Map exception types to HTTP status codes (ValidationError→400, ValueError→404, ClientError→500)
    - Implement user-friendly error messages (no technical details exposed)
    - Log all errors to CloudWatch with structured logging (error code, message, stack trace, request_id)
    - _Requirements: 15.1, 15.4_
  
  - [ ] 10.2 Implement retry logic for LLM calls
    - Add retry decorator with exponential backoff (1s, 2s, 4s)
    - Implement fallback to cached data on retry exhaustion
    - Log retry attempts and failures to CloudWatch
    - Handle timeout errors separately
    - _Requirements: 15.2, 15.3_
  
  - [ ]* 10.3 Write property tests for error handling
    - **Property 36: Service Failure Error Messages**
    - **Property 37: LLM Retry Logic**
    - **Property 38: Fallback to Cache on Retry Exhaustion**
    - **Property 39: Error Logging to CloudWatch**
    - **Property 40: Graceful Degradation**
    - **Validates: Requirements 15.1, 15.2, 15.3, 15.4, 15.5**

- [ ] 11. Checkpoint - Ensure API layer tests pass
  - Run all property tests for API handlers
  - Test error handling with various failure scenarios (invalid input, missing resources, service failures)
  - Verify retry logic and fallback mechanisms work correctly
  - Test all API endpoints with Postman or curl
  - Verify CloudWatch logging is working
  - Ask the user if questions arise

- [ ] 12. Implement Interface Layer - React web application
  - [ ] 12.1 Set up React project structure and routing
    - Create components directory structure (/components, /pages, /hooks, /utils)
    - Set up React Router with routes: /, /dashboard, /scheme/:id
    - Create language context for multilingual support (LanguageContext)
    - Set up Tailwind CSS configuration with custom theme
    - Create API client utility with axios
    - _Requirements: 9.1, 9.2, 9.3, 9.4, 9.6_
  
  - [ ] 12.2 Implement Profile Input screen
    - Create ProfileForm component with all input fields (age, gender, income, location, education, occupation)
    - Create LanguageSelector component (Telugu, Hindi, English)
    - Implement client-side form validation
    - Call POST /api/profile on submit
    - Navigate to dashboard on success
    - Display validation errors inline
    - _Requirements: 9.1, 1.1, 1.2, 1.5_
  
  - [ ] 12.3 Implement Eligible Schemes Dashboard
    - Create SchemeCard component with urgency badges (color-coded: red=Critical, orange=High, green=Normal)
    - Create UrgencyFilter component (All, Critical, High, Normal)
    - Fetch eligible schemes on mount (GET /api/eligible-schemes)
    - Display schemes sorted by urgency
    - Implement filtering by urgency tag
    - Add navigation to scheme detail view
    - Show loading state and error handling
    - _Requirements: 9.2, 4.1, 4.2, 4.3, 4.4_
  
  - [ ] 12.4 Implement Scheme Detail View
    - Create SchemeHeader component with deadline and urgency badge
    - Display simplified description, benefits, and process
    - Display required documents as checklist
    - Implement voice toggle for audio playback
    - Call POST /api/text-to-speech for audio generation
    - Play audio using HTML5 audio element
    - _Requirements: 9.3, 5.1, 5.2_
  
  - [ ] 12.5 Implement Ask AI section in Scheme Detail View
    - Create QuestionInput component (text or voice)
    - Create VoiceRecorder component with MediaRecorder API
    - Implement waveform visualization during recording
    - Call POST /api/voice-input for voice questions
    - Call POST /api/ask-question for answers
    - Display answers with voice playback option
    - Show loading state during processing
    - _Requirements: 9.4, 7.1, 7.2, 7.4_
  
  - [ ] 12.6 Implement language selection persistence
    - Store selected language in localStorage
    - Apply language to all API calls (query parameter or header)
    - Update UI text based on selected language (create translation files)
    - Persist language selection across page refreshes
    - _Requirements: 9.6_
  
  - [ ]* 12.7 Write property test for language selection
    - **Property 27: Language Selection Persistence**
    - **Validates: Requirements 9.6**
  
  - [ ] 12.8 Implement responsive design and accessibility
    - Ensure mobile-first responsive design (breakpoints: sm, md, lg)
    - Implement large touch targets (minimum 44x44px)
    - Use high contrast colors for outdoor visibility
    - Add ARIA labels for screen readers
    - Test on mobile devices (iOS Safari, Android Chrome)
    - _Requirements: 9.7_

- [ ] 13. Implement Community Risk Dashboard (Optional)
  - [ ] 13.1 Create data aggregation functions
    - Write aggregate_by_geography() function
    - Calculate application rates by region (views / eligible users)
    - Identify low-awareness schemes (view rate < 10%)
    - Ensure all data is anonymized (no user_id, no exact locations)
    - _Requirements: 14.1, 14.2, 14.3, 14.4_
  
  - [ ]* 13.2 Write property tests for dashboard
    - **Property 32: PII Anonymization in Logs**
    - **Property 33: Dashboard Data Anonymization**
    - **Property 34: Application Rate Calculation**
    - **Property 35: Low Awareness Scheme Identification**
    - **Validates: Requirements 13.4, 14.1, 14.2, 14.3, 14.4**
  
  - [ ] 13.3 Create dashboard UI component
    - Display aggregated statistics by region (map or table)
    - Show scheme application rates with charts
    - Highlight low-awareness schemes
    - Add filters for date range and region
    - _Requirements: 14.1, 14.2, 14.3_

- [ ] 14. Deploy infrastructure and seed data
  - [ ] 14.1 Deploy AWS infrastructure
    - Deploy DynamoDB tables with SAM/CDK (enable TTL on SchemeSummaries)
    - Deploy Lambda functions with appropriate memory and timeout settings
    - Deploy API Gateway with CORS configuration
    - Configure IAM roles and permissions (least privilege)
    - Set up CloudWatch logging and alarms (error rate, latency, cache miss rate)
    - Configure environment variables for all Lambda functions
    - _Requirements: 2.1, 8.1, 8.8, 12.1, 12.2, 15.4_
  
  - [ ] 14.2 Seed scheme database
    - Create seed data with realistic government schemes (minimum 10 schemes)
    - Include schemes with various eligibility criteria (age, income, gender, geography, education)
    - Include schemes with different deadline urgencies (Critical, High, Normal)
    - Include schemes for different states and districts
    - Upload to DynamoDB Schemes table using batch write
    - _Requirements: 2.1, 2.2_
  
  - [ ] 14.3 Deploy React application
    - Build React app for production (npm run build)
    - Upload to S3 bucket with public read access
    - Configure CloudFront distribution for CDN
    - Set up custom domain with Route 53 (optional)
    - Configure HTTPS with ACM certificate
    - _Requirements: 9.1, 9.2, 9.3, 9.4_

- [ ] 15. Final checkpoint - End-to-end testing
  - Test complete user flow: profile creation → scheme matching → scheme details → Q&A
  - Test voice interaction flow (record question → transcribe → answer → synthesize)
  - Test multilingual support (Telugu, Hindi, English)
  - Verify anti-hallucination validation works (check logs for rejected outputs)
  - Verify caching reduces costs (check CloudWatch metrics for cache hit rate)
  - Run all property tests and verify 100% pass rate
  - Test error scenarios (invalid input, service failures, expired schemes)
  - Test on multiple devices and browsers
  - Ask the user if questions arise

- [ ] 16. Create documentation for hackathon submission
  - [ ] 16.1 Write README.md
    - Project overview and problem statement
    - Architecture diagram (4-layer design)
    - Setup and deployment instructions
    - API documentation with example requests/responses
    - Demo video link
    - Technology stack and key features
    - _Requirements: All_
  
  - [ ] 16.2 Create architecture diagram
    - Visual representation of 4-layer architecture (Data, Intelligence, Application, Interface)
    - Show data flow from user to LLM to response
    - Highlight anti-hallucination mechanisms (verified data → LLM → validation)
    - Show caching layer for cost optimization
    - Include AWS services used (DynamoDB, Lambda, Bedrock, Transcribe, Polly, S3, API Gateway)
    - _Requirements: All_
  
  - [ ] 16.3 Prepare demo script and video
    - User profile creation demo (show form validation)
    - Scheme matching with urgency demo (show Critical/High/Normal tags)
    - Voice interaction demo (record question, hear answer)
    - Multilingual support demo (switch between Telugu, Hindi, English)
    - Anti-hallucination validation demo (show logs of rejected outputs)
    - Record 3-5 minute demo video
    - _Requirements: All_

## Notes

- Tasks marked with `*` are optional property-based tests that can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation and allow for user feedback
- Property tests validate universal correctness properties across randomized inputs (minimum 100 iterations each)
- Unit tests (not listed as separate tasks) should be written alongside implementation for specific examples and edge cases
- For hackathon scope, prioritize core functionality: eligibility matching, simplification, urgency prioritization, and anti-hallucination
- Optional Community Risk Dashboard (task 13) can be deferred if time is limited
- Focus on demonstrating the key differentiators: AI-powered matching, multilingual voice support, and anti-hallucination architecture
- The data layer is complete (tasks 2.1-2.7), focus now shifts to intelligence layer and API handlers
- All Lambda handlers have skeleton implementations, need to add business logic
- Testing strategy: Write property tests for core correctness properties, unit tests for edge cases and integration points

