"""
DynamoDB Table Schema Definitions for Vani-Setu Platform

This module defines the schema structures for all DynamoDB tables used in the platform.
These schemas serve as documentation and validation references for data access operations.

Requirements: 2.1, 2.2
"""

from typing import TypedDict, Optional, List, Dict, Any
from datetime import datetime


# ============================================================================
# Schemes Table Schema
# ============================================================================

class GeographySchema(TypedDict, total=False):
    """Geography criteria for scheme eligibility"""
    state: Optional[str]
    districts: Optional[List[str]]


class EligibilityCriteriaSchema(TypedDict, total=False):
    """Eligibility criteria for a government scheme"""
    age_min: Optional[int]
    age_max: Optional[int]
    income_max: Optional[int]
    gender: Optional[str]  # "Male", "Female", "All"
    education_min: Optional[str]
    occupation: Optional[List[str]]
    geography: GeographySchema


class SchemeSchema(TypedDict):
    """
    Schemes Table Schema
    
    Primary Key: scheme_id (String)
    GSI: deadline-index (deadline as HASH key)
    GSI: geography-index (state as HASH key)
    
    This table stores verified government scheme data.
    """
    scheme_id: str  # PK - UUID
    name: str
    description: str  # Official description text
    deadline: str  # ISO 8601 date format
    eligibility_criteria: EligibilityCriteriaSchema
    required_documents: List[str]
    benefits: str
    application_process: str
    source_url: str
    last_updated: str  # ISO 8601 timestamp


# ============================================================================
# Users Table Schema
# ============================================================================

class LocationSchema(TypedDict):
    """User location information"""
    state: str
    district: str


class UserSchema(TypedDict):
    """
    Users Table Schema
    
    Primary Key: user_id (String)
    
    This table stores user profile data for eligibility matching.
    """
    user_id: str  # PK - UUID
    age: int
    gender: str  # "Male", "Female", "Other"
    income: int  # Annual income in INR
    location: LocationSchema
    education: str  # "None", "Primary", "Secondary", "Graduate", "Postgraduate"
    occupation: str
    preferred_language: str  # "te", "hi", "en"
    created_at: str  # ISO 8601 timestamp
    updated_at: str  # ISO 8601 timestamp


# ============================================================================
# SchemeSummaries Table Schema
# ============================================================================

class SchemeSummarySchema(TypedDict):
    """
    SchemeSummaries Table Schema
    
    Primary Key: summary_id (String) - Composite key format: scheme_id#language
    TTL: Enabled on 'ttl' attribute (Unix timestamp)
    
    This table caches LLM-generated simplified scheme explanations.
    """
    summary_id: str  # PK - Format: "scheme_id#language"
    scheme_id: str
    language: str  # "te", "hi", "en"
    simplified_description: str
    simplified_benefits: str
    simplified_process: str
    generated_at: str  # ISO 8601 timestamp
    scheme_version: str  # For cache invalidation (matches scheme.last_updated)
    ttl: int  # Unix timestamp for auto-expiration


# ============================================================================
# Interactions Table Schema
# ============================================================================

class InteractionSchema(TypedDict):
    """
    Interactions Table Schema
    
    Primary Key: interaction_id (String)
    GSI: user_id-index (user_id as HASH key)
    
    This table logs user interactions for analytics and history.
    """
    interaction_id: str  # PK - UUID
    user_id: str
    scheme_id: str
    interaction_type: str  # "view", "question", "voice_input"
    question: Optional[str]
    response: Optional[str]
    timestamp: str  # ISO 8601 timestamp


# ============================================================================
# Table Names and Index Names
# ============================================================================

class TableNames:
    """DynamoDB table names (environment-specific via config)"""
    SCHEMES = "vani-setu-schemes"
    USERS = "vani-setu-users"
    SUMMARIES = "vani-setu-summaries"
    INTERACTIONS = "vani-setu-interactions"


class IndexNames:
    """Global Secondary Index names"""
    SCHEMES_DEADLINE = "deadline-index"
    SCHEMES_GEOGRAPHY = "geography-index"
    INTERACTIONS_USER = "user_id-index"


# ============================================================================
# Schema Validation Constants
# ============================================================================

class ValidationConstants:
    """Constants for schema validation"""
    
    # User profile constraints
    MIN_AGE = 0
    MAX_AGE = 120
    MIN_INCOME = 0
    
    # Valid enum values
    VALID_GENDERS = ["Male", "Female", "Other"]
    VALID_EDUCATION_LEVELS = ["None", "Primary", "Secondary", "Graduate", "Postgraduate"]
    VALID_LANGUAGES = ["te", "hi", "en"]
    VALID_INTERACTION_TYPES = ["view", "question", "voice_input"]
    
    # Scheme eligibility
    VALID_SCHEME_GENDERS = ["Male", "Female", "All"]


# ============================================================================
# Helper Functions
# ============================================================================

def create_summary_id(scheme_id: str, language: str) -> str:
    """
    Create composite key for SchemeSummaries table
    
    Args:
        scheme_id: UUID of the scheme
        language: Language code (te, hi, en)
    
    Returns:
        Composite key in format: scheme_id#language
    """
    return f"{scheme_id}#{language}"


def parse_summary_id(summary_id: str) -> tuple[str, str]:
    """
    Parse composite key from SchemeSummaries table
    
    Args:
        summary_id: Composite key in format: scheme_id#language
    
    Returns:
        Tuple of (scheme_id, language)
    """
    parts = summary_id.split("#")
    if len(parts) != 2:
        raise ValueError(f"Invalid summary_id format: {summary_id}")
    return parts[0], parts[1]


def calculate_ttl(days: int = 30) -> int:
    """
    Calculate TTL timestamp for cache expiration
    
    Args:
        days: Number of days until expiration (default: 30)
    
    Returns:
        Unix timestamp for expiration
    """
    from datetime import datetime, timedelta, timezone
    expiration = datetime.now(timezone.utc) + timedelta(days=days)
    return int(expiration.timestamp())


# ============================================================================
# Schema Documentation
# ============================================================================

SCHEMA_DOCUMENTATION = {
    "Schemes": {
        "description": "Stores verified government scheme data",
        "primary_key": "scheme_id (String)",
        "gsi": [
            "deadline-index: Query schemes by deadline for urgency sorting",
            "geography-index: Query schemes by state for location-based filtering"
        ],
        "requirements": ["2.1", "2.2"]
    },
    "Users": {
        "description": "Stores user profile data for eligibility matching",
        "primary_key": "user_id (String)",
        "gsi": [],
        "requirements": ["1.1", "1.2", "1.3", "1.4"]
    },
    "SchemeSummaries": {
        "description": "Caches LLM-generated simplified scheme explanations",
        "primary_key": "summary_id (String) - Format: scheme_id#language",
        "gsi": [],
        "ttl": "Enabled on 'ttl' attribute for automatic cache expiration",
        "requirements": ["5.5", "5.6", "11.1", "11.2", "11.3"]
    },
    "Interactions": {
        "description": "Logs user interactions for analytics and history",
        "primary_key": "interaction_id (String)",
        "gsi": [
            "user_id-index: Query all interactions for a specific user"
        ],
        "requirements": ["7.5", "13.4"]
    }
}
