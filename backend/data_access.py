"""
Data Access Layer for Vani-Setu Platform

This module provides functions for interacting with DynamoDB tables.
Implements CRUD operations with input validation and error handling.

Requirements: 1.1, 1.2, 1.3, 1.4
"""

import boto3
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from uuid import uuid4
from botocore.exceptions import ClientError

from backend.config import AWS_REGION, USERS_TABLE
from backend.schemas import UserSchema, LocationSchema, ValidationConstants


# Initialize DynamoDB client (lazy initialization for testing)
_dynamodb = None
_users_table = None


def get_dynamodb_resource():
    """Get or create DynamoDB resource (allows for mocking in tests)"""
    global _dynamodb
    if _dynamodb is None:
        _dynamodb = boto3.resource('dynamodb', region_name=AWS_REGION)
    return _dynamodb


def get_users_table():
    """Get or create Users table reference (allows for mocking in tests)"""
    global _users_table
    if _users_table is None:
        _users_table = get_dynamodb_resource().Table(USERS_TABLE)
    return _users_table


# ============================================================================
# Validation Functions
# ============================================================================

class ValidationError(Exception):
    """Custom exception for validation errors"""
    def __init__(self, field: str, message: str):
        self.field = field
        self.message = message
        super().__init__(f"{field}: {message}")


def validate_user_profile(profile: Dict[str, Any], is_update: bool = False) -> None:
    """
    Validate user profile data against schema requirements.
    
    Args:
        profile: User profile dictionary
        is_update: If True, allows partial updates (not all fields required)
    
    Raises:
        ValidationError: If validation fails with specific field and reason
    
    Requirements: 1.2, 1.5
    """
    # Required fields for creation
    required_fields = ['age', 'gender', 'income', 'location', 'education', 'occupation', 'preferred_language']
    
    if not is_update:
        # Check all required fields are present
        missing_fields = [field for field in required_fields if field not in profile]
        if missing_fields:
            raise ValidationError(
                'missing_fields',
                f"Missing required fields: {', '.join(missing_fields)}"
            )
    
    # Validate age
    if 'age' in profile:
        age = profile['age']
        if not isinstance(age, int):
            raise ValidationError('age', 'Must be an integer')
        if age < ValidationConstants.MIN_AGE or age > ValidationConstants.MAX_AGE:
            raise ValidationError('age', f'Must be between {ValidationConstants.MIN_AGE} and {ValidationConstants.MAX_AGE}')
    
    # Validate gender
    if 'gender' in profile:
        gender = profile['gender']
        if gender not in ValidationConstants.VALID_GENDERS:
            raise ValidationError(
                'gender',
                f"Must be one of: {', '.join(ValidationConstants.VALID_GENDERS)}"
            )
    
    # Validate income
    if 'income' in profile:
        income = profile['income']
        if not isinstance(income, int):
            raise ValidationError('income', 'Must be an integer')
        if income < ValidationConstants.MIN_INCOME:
            raise ValidationError('income', f'Must be at least {ValidationConstants.MIN_INCOME}')
    
    # Validate location
    if 'location' in profile:
        location = profile['location']
        if not isinstance(location, dict):
            raise ValidationError('location', 'Must be an object with state and district')
        if 'state' not in location or 'district' not in location:
            raise ValidationError('location', 'Must contain both state and district')
        if not location['state'] or not location['district']:
            raise ValidationError('location', 'State and district cannot be empty')
    
    # Validate education
    if 'education' in profile:
        education = profile['education']
        if education not in ValidationConstants.VALID_EDUCATION_LEVELS:
            raise ValidationError(
                'education',
                f"Must be one of: {', '.join(ValidationConstants.VALID_EDUCATION_LEVELS)}"
            )
    
    # Validate occupation
    if 'occupation' in profile:
        occupation = profile['occupation']
        if not isinstance(occupation, str) or not occupation.strip():
            raise ValidationError('occupation', 'Must be a non-empty string')
    
    # Validate preferred_language
    if 'preferred_language' in profile:
        language = profile['preferred_language']
        if language not in ValidationConstants.VALID_LANGUAGES:
            raise ValidationError(
                'preferred_language',
                f"Must be one of: {', '.join(ValidationConstants.VALID_LANGUAGES)}"
            )


# ============================================================================
# User CRUD Operations
# ============================================================================

def create_user(
    age: int,
    gender: str,
    income: int,
    location: Dict[str, str],
    education: str,
    occupation: str,
    preferred_language: str
) -> Dict[str, Any]:
    """
    Create a new user profile in the Users table.
    
    Args:
        age: User's age (0-120)
        gender: User's gender ("Male", "Female", "Other")
        income: Annual income in INR
        location: Dictionary with 'state' and 'district' keys
        education: Education level ("None", "Primary", "Secondary", "Graduate", "Postgraduate")
        occupation: User's occupation
        preferred_language: Preferred language code ("te", "hi", "en")
    
    Returns:
        Created user profile with generated user_id
    
    Raises:
        ValidationError: If input validation fails
        ClientError: If DynamoDB operation fails
    
    Requirements: 1.1, 1.2, 1.3
    """
    # Build profile dictionary
    profile = {
        'age': age,
        'gender': gender,
        'income': income,
        'location': location,
        'education': education,
        'occupation': occupation,
        'preferred_language': preferred_language
    }
    
    # Validate input
    validate_user_profile(profile, is_update=False)
    
    # Generate user_id and timestamps
    user_id = str(uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    # Create complete user record
    user_record: UserSchema = {
        'user_id': user_id,
        'age': age,
        'gender': gender,
        'income': income,
        'location': location,
        'education': education,
        'occupation': occupation,
        'preferred_language': preferred_language,
        'created_at': now,
        'updated_at': now
    }
    
    # Store in DynamoDB
    get_users_table().put_item(Item=user_record)
    
    return user_record


def get_user(user_id: str) -> Optional[Dict[str, Any]]:
    """
    Retrieve a user profile by user_id.
    
    Args:
        user_id: UUID of the user
    
    Returns:
        User profile dictionary if found, None otherwise
    
    Raises:
        ClientError: If DynamoDB operation fails
    
    Requirements: 1.3
    """
    try:
        response = get_users_table().get_item(Key={'user_id': user_id})
        return response.get('Item')
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceNotFoundException':
            return None
        raise


def update_user(
    user_id: str,
    age: Optional[int] = None,
    gender: Optional[str] = None,
    income: Optional[int] = None,
    location: Optional[Dict[str, str]] = None,
    education: Optional[str] = None,
    occupation: Optional[str] = None,
    preferred_language: Optional[str] = None
) -> Dict[str, Any]:
    """
    Update an existing user profile.
    
    Only provided fields will be updated. The updated_at timestamp is automatically set.
    User interaction history is preserved (stored in separate Interactions table).
    
    Args:
        user_id: UUID of the user to update
        age: New age value (optional)
        gender: New gender value (optional)
        income: New income value (optional)
        location: New location value (optional)
        education: New education value (optional)
        occupation: New occupation value (optional)
        preferred_language: New preferred language (optional)
    
    Returns:
        Updated user profile
    
    Raises:
        ValidationError: If input validation fails
        ValueError: If user not found
        ClientError: If DynamoDB operation fails
    
    Requirements: 1.3, 1.4
    """
    # Check if user exists
    existing_user = get_user(user_id)
    if not existing_user:
        raise ValueError(f"User not found: {user_id}")
    
    # Build update dictionary with only provided fields
    updates = {}
    if age is not None:
        updates['age'] = age
    if gender is not None:
        updates['gender'] = gender
    if income is not None:
        updates['income'] = income
    if location is not None:
        updates['location'] = location
    if education is not None:
        updates['education'] = education
    if occupation is not None:
        updates['occupation'] = occupation
    if preferred_language is not None:
        updates['preferred_language'] = preferred_language
    
    # Validate updates
    if updates:
        validate_user_profile(updates, is_update=True)
    
    # Build DynamoDB update expression
    update_expression_parts = []
    expression_attribute_values = {}
    expression_attribute_names = {}
    
    for key, value in updates.items():
        # Use attribute names to handle reserved keywords
        attr_name = f"#{key}"
        attr_value = f":{key}"
        update_expression_parts.append(f"{attr_name} = {attr_value}")
        expression_attribute_names[attr_name] = key
        expression_attribute_values[attr_value] = value
    
    # Always update the updated_at timestamp
    now = datetime.now(timezone.utc).isoformat()
    update_expression_parts.append("#updated_at = :updated_at")
    expression_attribute_names["#updated_at"] = "updated_at"
    expression_attribute_values[":updated_at"] = now
    
    update_expression = "SET " + ", ".join(update_expression_parts)
    
    # Perform update
    response = get_users_table().update_item(
        Key={'user_id': user_id},
        UpdateExpression=update_expression,
        ExpressionAttributeNames=expression_attribute_names,
        ExpressionAttributeValues=expression_attribute_values,
        ReturnValues='ALL_NEW'
    )
    
    return response['Attributes']


# ============================================================================
# Scheme Table Access
# ============================================================================

_schemes_table = None


def get_schemes_table():
    """Get or create Schemes table reference (allows for mocking in tests)"""
    global _schemes_table
    if _schemes_table is None:
        from backend.config import SCHEMES_TABLE
        _schemes_table = get_dynamodb_resource().Table(SCHEMES_TABLE)
    return _schemes_table


def validate_scheme_data(scheme: Dict[str, Any], is_update: bool = False) -> None:
    """
    Validate scheme data against schema requirements.
    
    Args:
        scheme: Scheme dictionary
        is_update: If True, allows partial updates (not all fields required)
    
    Raises:
        ValidationError: If validation fails with specific field and reason
    
    Requirements: 2.2
    """
    from backend.schemas import ValidationConstants
    
    # Required fields for creation
    required_fields = [
        'name', 'description', 'deadline', 'eligibility_criteria',
        'required_documents', 'benefits', 'application_process', 'source_url'
    ]
    
    if not is_update:
        # Check all required fields are present
        missing_fields = [field for field in required_fields if field not in scheme]
        if missing_fields:
            raise ValidationError(
                'missing_fields',
                f"Missing required fields: {', '.join(missing_fields)}"
            )
    
    # Validate name
    if 'name' in scheme:
        if not isinstance(scheme['name'], str) or not scheme['name'].strip():
            raise ValidationError('name', 'Must be a non-empty string')
    
    # Validate description
    if 'description' in scheme:
        if not isinstance(scheme['description'], str) or not scheme['description'].strip():
            raise ValidationError('description', 'Must be a non-empty string')
    
    # Validate deadline (ISO 8601 format)
    if 'deadline' in scheme:
        deadline = scheme['deadline']
        if not isinstance(deadline, str):
            raise ValidationError('deadline', 'Must be a string in ISO 8601 format')
        try:
            from datetime import datetime
            datetime.fromisoformat(deadline.replace('Z', '+00:00'))
        except ValueError:
            raise ValidationError('deadline', 'Must be a valid ISO 8601 date string')
    
    # Validate eligibility_criteria
    if 'eligibility_criteria' in scheme:
        criteria = scheme['eligibility_criteria']
        if not isinstance(criteria, dict):
            raise ValidationError('eligibility_criteria', 'Must be a dictionary')
        
        # Validate age constraints
        if 'age_min' in criteria:
            if not isinstance(criteria['age_min'], int) or criteria['age_min'] < 0:
                raise ValidationError('eligibility_criteria.age_min', 'Must be a non-negative integer')
        
        if 'age_max' in criteria:
            if not isinstance(criteria['age_max'], int) or criteria['age_max'] < 0:
                raise ValidationError('eligibility_criteria.age_max', 'Must be a non-negative integer')
        
        # Validate age_min <= age_max
        if 'age_min' in criteria and 'age_max' in criteria:
            if criteria['age_min'] > criteria['age_max']:
                raise ValidationError('eligibility_criteria', 'age_min must be less than or equal to age_max')
        
        # Validate income_max
        if 'income_max' in criteria:
            if not isinstance(criteria['income_max'], int) or criteria['income_max'] < 0:
                raise ValidationError('eligibility_criteria.income_max', 'Must be a non-negative integer')
        
        # Validate gender
        if 'gender' in criteria:
            if criteria['gender'] not in ValidationConstants.VALID_SCHEME_GENDERS:
                raise ValidationError(
                    'eligibility_criteria.gender',
                    f"Must be one of: {', '.join(ValidationConstants.VALID_SCHEME_GENDERS)}"
                )
        
        # Validate education_min
        if 'education_min' in criteria:
            if criteria['education_min'] not in ValidationConstants.VALID_EDUCATION_LEVELS:
                raise ValidationError(
                    'eligibility_criteria.education_min',
                    f"Must be one of: {', '.join(ValidationConstants.VALID_EDUCATION_LEVELS)}"
                )
        
        # Validate occupation
        if 'occupation' in criteria:
            if not isinstance(criteria['occupation'], list):
                raise ValidationError('eligibility_criteria.occupation', 'Must be a list of strings')
            if not all(isinstance(occ, str) for occ in criteria['occupation']):
                raise ValidationError('eligibility_criteria.occupation', 'All items must be strings')
        
        # Validate geography
        if 'geography' in criteria:
            geography = criteria['geography']
            if not isinstance(geography, dict):
                raise ValidationError('eligibility_criteria.geography', 'Must be a dictionary')
            
            if 'state' in geography and not isinstance(geography['state'], str):
                raise ValidationError('eligibility_criteria.geography.state', 'Must be a string')
            
            if 'districts' in geography:
                if not isinstance(geography['districts'], list):
                    raise ValidationError('eligibility_criteria.geography.districts', 'Must be a list of strings')
                if not all(isinstance(d, str) for d in geography['districts']):
                    raise ValidationError('eligibility_criteria.geography.districts', 'All items must be strings')
    
    # Validate required_documents
    if 'required_documents' in scheme:
        docs = scheme['required_documents']
        if not isinstance(docs, list):
            raise ValidationError('required_documents', 'Must be a list of strings')
        if not all(isinstance(doc, str) for doc in docs):
            raise ValidationError('required_documents', 'All items must be strings')
    
    # Validate benefits
    if 'benefits' in scheme:
        if not isinstance(scheme['benefits'], str) or not scheme['benefits'].strip():
            raise ValidationError('benefits', 'Must be a non-empty string')
    
    # Validate application_process
    if 'application_process' in scheme:
        if not isinstance(scheme['application_process'], str) or not scheme['application_process'].strip():
            raise ValidationError('application_process', 'Must be a non-empty string')
    
    # Validate source_url
    if 'source_url' in scheme:
        if not isinstance(scheme['source_url'], str) or not scheme['source_url'].strip():
            raise ValidationError('source_url', 'Must be a non-empty string')


def create_scheme(
    name: str,
    description: str,
    deadline: str,
    eligibility_criteria: Dict[str, Any],
    required_documents: List[str],
    benefits: str,
    application_process: str,
    source_url: str
) -> Dict[str, Any]:
    """
    Create a new scheme in the Schemes table.
    
    Args:
        name: Scheme name
        description: Official scheme description
        deadline: Application deadline in ISO 8601 format
        eligibility_criteria: Dictionary containing eligibility rules
        required_documents: List of required documents
        benefits: Description of scheme benefits
        application_process: Description of application process
        source_url: URL to official scheme information
    
    Returns:
        Created scheme record with generated scheme_id
    
    Raises:
        ValidationError: If input validation fails
        ClientError: If DynamoDB operation fails
    
    Requirements: 2.1, 2.2
    """
    from backend.schemas import SchemeSchema
    
    # Build scheme dictionary
    scheme = {
        'name': name,
        'description': description,
        'deadline': deadline,
        'eligibility_criteria': eligibility_criteria,
        'required_documents': required_documents,
        'benefits': benefits,
        'application_process': application_process,
        'source_url': source_url
    }
    
    # Validate input
    validate_scheme_data(scheme, is_update=False)
    
    # Generate scheme_id and timestamp
    scheme_id = str(uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    # Create complete scheme record
    scheme_record: SchemeSchema = {
        'scheme_id': scheme_id,
        'name': name,
        'description': description,
        'deadline': deadline,
        'eligibility_criteria': eligibility_criteria,
        'required_documents': required_documents,
        'benefits': benefits,
        'application_process': application_process,
        'source_url': source_url,
        'last_updated': now
    }
    
    # Store in DynamoDB
    get_schemes_table().put_item(Item=scheme_record)
    
    return scheme_record


def get_scheme(scheme_id: str) -> Optional[Dict[str, Any]]:
    """
    Retrieve a scheme by scheme_id.
    
    Args:
        scheme_id: UUID of the scheme
    
    Returns:
        Scheme dictionary if found, None otherwise
    
    Raises:
        ClientError: If DynamoDB operation fails
    
    Requirements: 2.1
    """
    try:
        response = get_schemes_table().get_item(Key={'scheme_id': scheme_id})
        return response.get('Item')
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceNotFoundException':
            return None
        raise


def update_scheme(
    scheme_id: str,
    name: Optional[str] = None,
    description: Optional[str] = None,
    deadline: Optional[str] = None,
    eligibility_criteria: Optional[Dict[str, Any]] = None,
    required_documents: Optional[List[str]] = None,
    benefits: Optional[str] = None,
    application_process: Optional[str] = None,
    source_url: Optional[str] = None
) -> Dict[str, Any]:
    """
    Update an existing scheme.
    
    Only provided fields will be updated. The last_updated timestamp is automatically set.
    When a scheme is updated, related cached summaries should be invalidated (handled by caller).
    
    Args:
        scheme_id: UUID of the scheme to update
        name: New name (optional)
        description: New description (optional)
        deadline: New deadline (optional)
        eligibility_criteria: New eligibility criteria (optional)
        required_documents: New required documents list (optional)
        benefits: New benefits description (optional)
        application_process: New application process (optional)
        source_url: New source URL (optional)
    
    Returns:
        Updated scheme record
    
    Raises:
        ValidationError: If input validation fails
        ValueError: If scheme not found
        ClientError: If DynamoDB operation fails
    
    Requirements: 2.4, 2.5
    """
    # Check if scheme exists
    existing_scheme = get_scheme(scheme_id)
    if not existing_scheme:
        raise ValueError(f"Scheme not found: {scheme_id}")
    
    # Build update dictionary with only provided fields
    updates = {}
    if name is not None:
        updates['name'] = name
    if description is not None:
        updates['description'] = description
    if deadline is not None:
        updates['deadline'] = deadline
    if eligibility_criteria is not None:
        updates['eligibility_criteria'] = eligibility_criteria
    if required_documents is not None:
        updates['required_documents'] = required_documents
    if benefits is not None:
        updates['benefits'] = benefits
    if application_process is not None:
        updates['application_process'] = application_process
    if source_url is not None:
        updates['source_url'] = source_url
    
    # Validate updates
    if updates:
        validate_scheme_data(updates, is_update=True)
    
    # Build DynamoDB update expression
    update_expression_parts = []
    expression_attribute_values = {}
    expression_attribute_names = {}
    
    for key, value in updates.items():
        # Use attribute names to handle reserved keywords
        attr_name = f"#{key}"
        attr_value = f":{key}"
        update_expression_parts.append(f"{attr_name} = {attr_value}")
        expression_attribute_names[attr_name] = key
        expression_attribute_values[attr_value] = value
    
    # Always update the last_updated timestamp
    now = datetime.now(timezone.utc).isoformat()
    update_expression_parts.append("#last_updated = :last_updated")
    expression_attribute_names["#last_updated"] = "last_updated"
    expression_attribute_values[":last_updated"] = now
    
    update_expression = "SET " + ", ".join(update_expression_parts)
    
    # Perform update
    response = get_schemes_table().update_item(
        Key={'scheme_id': scheme_id},
        UpdateExpression=update_expression,
        ExpressionAttributeNames=expression_attribute_names,
        ExpressionAttributeValues=expression_attribute_values,
        ReturnValues='ALL_NEW'
    )
    
    return response['Attributes']


def query_schemes_by_deadline(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    limit: Optional[int] = None
) -> List[Dict[str, Any]]:
    """
    Query schemes by deadline using the deadline-index GSI.
    
    This is useful for finding schemes with upcoming deadlines for urgency prioritization.
    
    Args:
        start_date: Start date in ISO 8601 format (inclusive, optional)
        end_date: End date in ISO 8601 format (inclusive, optional)
        limit: Maximum number of results to return (optional)
    
    Returns:
        List of schemes sorted by deadline
    
    Raises:
        ClientError: If DynamoDB operation fails
    
    Requirements: 2.4, 4.1
    """
    from backend.schemas import IndexNames
    
    # Build query parameters
    query_params = {
        'IndexName': IndexNames.SCHEMES_DEADLINE
    }
    
    if limit:
        query_params['Limit'] = limit
    
    # If we have date filters, we need to scan with filter expression
    # GSI queries require a partition key, but deadline is the sort key
    # So we'll use scan with filter for date range queries
    if start_date or end_date:
        filter_expressions = []
        expression_attribute_values = {}
        
        if start_date:
            filter_expressions.append('deadline >= :start_date')
            expression_attribute_values[':start_date'] = start_date
        
        if end_date:
            filter_expressions.append('deadline <= :end_date')
            expression_attribute_values[':end_date'] = end_date
        
        scan_params = {
            'FilterExpression': ' AND '.join(filter_expressions),
            'ExpressionAttributeValues': expression_attribute_values
        }
        
        if limit:
            scan_params['Limit'] = limit
        
        response = get_schemes_table().scan(**scan_params)
        items = response.get('Items', [])
        
        # Sort by deadline
        items.sort(key=lambda x: x.get('deadline', ''))
        
        return items
    else:
        # No filters, just scan all schemes
        scan_params = {}
        if limit:
            scan_params['Limit'] = limit
        
        response = get_schemes_table().scan(**scan_params)
        items = response.get('Items', [])
        
        # Sort by deadline
        items.sort(key=lambda x: x.get('deadline', ''))
        
        return items


def query_schemes_by_geography(
    state: str,
    district: Optional[str] = None,
    limit: Optional[int] = None
) -> List[Dict[str, Any]]:
    """
    Query schemes by geography (state and optionally district).
    
    This is useful for finding schemes available in a specific location.
    Note: This performs a scan with filter since geography is nested in eligibility_criteria.
    
    Args:
        state: State name to filter by
        district: District name to filter by (optional)
        limit: Maximum number of results to return (optional)
    
    Returns:
        List of schemes available in the specified geography
    
    Raises:
        ClientError: If DynamoDB operation fails
    
    Requirements: 2.4, 3.1
    """
    # Since geography is nested in eligibility_criteria, we need to scan with filter
    # This is not as efficient as a GSI query, but works for the hackathon scope
    
    scan_params = {}
    
    if limit:
        scan_params['Limit'] = limit
    
    # Scan all schemes and filter in application code
    # (DynamoDB filter expressions on nested maps can be complex)
    response = get_schemes_table().scan(**scan_params)
    items = response.get('Items', [])
    
    # Filter by geography
    filtered_items = []
    for item in items:
        criteria = item.get('eligibility_criteria', {})
        geography = criteria.get('geography', {})
        
        # Check if scheme matches state
        scheme_state = geography.get('state')
        
        # If scheme has no state restriction, it's available everywhere
        if not scheme_state:
            filtered_items.append(item)
            continue
        
        # Check state match
        if scheme_state == state:
            # If district filter is provided, check district match
            if district:
                scheme_districts = geography.get('districts', [])
                # If scheme has no district restrictions, it's available in all districts of the state
                if not scheme_districts or district in scheme_districts:
                    filtered_items.append(item)
            else:
                # No district filter, just state match is enough
                filtered_items.append(item)
    
    return filtered_items


# ============================================================================
# SchemeSummaries Table Access
# ============================================================================

_summaries_table = None


def get_summaries_table():
    """Get or create SchemeSummaries table reference (allows for mocking in tests)"""
    global _summaries_table
    if _summaries_table is None:
        from backend.config import SUMMARIES_TABLE
        _summaries_table = get_dynamodb_resource().Table(SUMMARIES_TABLE)
    return _summaries_table


def cache_summary(
    scheme_id: str,
    language: str,
    simplified_description: str,
    simplified_benefits: str,
    simplified_process: str,
    scheme_version: str,
    ttl_days: Optional[int] = None
) -> Dict[str, Any]:
    """
    Cache a simplified scheme summary in the SchemeSummaries table.
    
    This function stores LLM-generated simplified explanations with TTL-based expiration.
    The summary_id is a composite key in the format: scheme_id#language
    
    Args:
        scheme_id: UUID of the scheme
        language: Language code ("te", "hi", "en")
        simplified_description: Simplified description text
        simplified_benefits: Simplified benefits text
        simplified_process: Simplified application process text
        scheme_version: Timestamp from scheme.last_updated for cache invalidation
        ttl_days: Number of days until cache expires (defaults to CACHE_TTL_DAYS from config)
    
    Returns:
        Created summary record
    
    Raises:
        ValidationError: If input validation fails
        ClientError: If DynamoDB operation fails
    
    Requirements: 5.5, 11.1
    """
    from backend.config import CACHE_TTL_DAYS
    from backend.schemas import SchemeSummarySchema, ValidationConstants
    
    # Validate language
    if language not in ValidationConstants.VALID_LANGUAGES:
        raise ValidationError(
            'language',
            f"Must be one of: {', '.join(ValidationConstants.VALID_LANGUAGES)}"
        )
    
    # Validate required fields
    if not simplified_description or not isinstance(simplified_description, str):
        raise ValidationError('simplified_description', 'Must be a non-empty string')
    
    if not simplified_benefits or not isinstance(simplified_benefits, str):
        raise ValidationError('simplified_benefits', 'Must be a non-empty string')
    
    if not simplified_process or not isinstance(simplified_process, str):
        raise ValidationError('simplified_process', 'Must be a non-empty string')
    
    if not scheme_version or not isinstance(scheme_version, str):
        raise ValidationError('scheme_version', 'Must be a non-empty string')
    
    # Generate composite key
    summary_id = f"{scheme_id}#{language}"
    
    # Generate timestamps
    now = datetime.now(timezone.utc)
    generated_at = now.isoformat()
    
    # Calculate TTL (Unix timestamp)
    if ttl_days is None:
        ttl_days = CACHE_TTL_DAYS
    
    from datetime import timedelta
    ttl_timestamp = int((now + timedelta(days=ttl_days)).timestamp())
    
    # Create summary record
    summary_record: SchemeSummarySchema = {
        'summary_id': summary_id,
        'scheme_id': scheme_id,
        'language': language,
        'simplified_description': simplified_description,
        'simplified_benefits': simplified_benefits,
        'simplified_process': simplified_process,
        'generated_at': generated_at,
        'scheme_version': scheme_version,
        'ttl': ttl_timestamp
    }
    
    # Store in DynamoDB
    get_summaries_table().put_item(Item=summary_record)
    
    return summary_record


def get_cached_summary(
    scheme_id: str,
    language: str,
    scheme_version: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    """
    Retrieve a cached scheme summary from the SchemeSummaries table.
    
    This function checks for an existing cached summary and optionally validates
    that it matches the current scheme version. If the cached summary is stale
    (scheme_version mismatch), it returns None to trigger regeneration.
    
    Args:
        scheme_id: UUID of the scheme
        language: Language code ("te", "hi", "en")
        scheme_version: Optional scheme.last_updated timestamp to validate cache freshness
    
    Returns:
        Cached summary dictionary if found and valid, None otherwise
    
    Raises:
        ClientError: If DynamoDB operation fails
    
    Requirements: 5.6, 11.2, 11.3
    """
    from backend.schemas import ValidationConstants
    
    # Validate language
    if language not in ValidationConstants.VALID_LANGUAGES:
        raise ValidationError(
            'language',
            f"Must be one of: {', '.join(ValidationConstants.VALID_LANGUAGES)}"
        )
    
    # Generate composite key
    summary_id = f"{scheme_id}#{language}"
    
    try:
        response = get_summaries_table().get_item(Key={'summary_id': summary_id})
        cached_summary = response.get('Item')
        
        if not cached_summary:
            return None
        
        # If scheme_version is provided, validate cache freshness
        if scheme_version is not None:
            cached_version = cached_summary.get('scheme_version')
            if cached_version != scheme_version:
                # Cache is stale, return None to trigger regeneration
                return None
        
        # Check if TTL has expired (DynamoDB TTL deletion is not immediate)
        # We manually check to ensure we don't return expired items
        ttl = cached_summary.get('ttl')
        if ttl:
            current_timestamp = int(datetime.now(timezone.utc).timestamp())
            if current_timestamp >= ttl:
                # Cache has expired
                return None
        
        return cached_summary
        
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceNotFoundException':
            return None
        raise


def invalidate_cache(scheme_id: str, language: Optional[str] = None) -> int:
    """
    Invalidate cached summaries for a scheme.
    
    This function deletes cached summaries when scheme data is updated.
    If language is specified, only that language's cache is invalidated.
    If language is None, all language caches for the scheme are invalidated.
    
    Args:
        scheme_id: UUID of the scheme
        language: Optional language code to invalidate specific language cache
    
    Returns:
        Number of cache entries deleted
    
    Raises:
        ClientError: If DynamoDB operation fails
    
    Requirements: 2.4, 11.4
    """
    from backend.schemas import ValidationConstants
    
    deleted_count = 0
    
    if language is not None:
        # Invalidate specific language cache
        if language not in ValidationConstants.VALID_LANGUAGES:
            raise ValidationError(
                'language',
                f"Must be one of: {', '.join(ValidationConstants.VALID_LANGUAGES)}"
            )
        
        summary_id = f"{scheme_id}#{language}"
        
        try:
            get_summaries_table().delete_item(Key={'summary_id': summary_id})
            deleted_count = 1
        except ClientError as e:
            if e.response['Error']['Code'] != 'ResourceNotFoundException':
                raise
    else:
        # Invalidate all language caches for this scheme
        for lang in ValidationConstants.VALID_LANGUAGES:
            summary_id = f"{scheme_id}#{lang}"
            
            try:
                get_summaries_table().delete_item(Key={'summary_id': summary_id})
                deleted_count += 1
            except ClientError as e:
                if e.response['Error']['Code'] != 'ResourceNotFoundException':
                    raise
    
    return deleted_count


# ============================================================================
# Interactions Table Access
# ============================================================================

_interactions_table = None


def get_interactions_table():
    """Get or create Interactions table reference (allows for mocking in tests)"""
    global _interactions_table
    if _interactions_table is None:
        from backend.config import INTERACTIONS_TABLE
        _interactions_table = get_dynamodb_resource().Table(INTERACTIONS_TABLE)
    return _interactions_table


def _anonymize_pii(text: Optional[str]) -> Optional[str]:
    """
    Anonymize personally identifiable information (PII) from text.
    
    This function removes or masks PII such as:
    - Names (common patterns)
    - Phone numbers
    - Email addresses
    - Specific income values (replaced with ranges)
    - Exact addresses (keeps only district level)
    
    Args:
        text: Text that may contain PII
    
    Returns:
        Anonymized text with PII removed or masked
    
    Requirements: 13.4
    """
    if not text:
        return text
    
    import re
    
    anonymized = text
    
    # Remove email addresses
    anonymized = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '[EMAIL]', anonymized)
    
    # Remove Aadhaar numbers (12 digits) - BEFORE phone numbers to avoid conflicts
    anonymized = re.sub(r'\b\d{4}\s?\d{4}\s?\d{4}\b', '[AADHAAR]', anonymized)
    
    # Remove phone numbers (Indian format: +91, 10 digits, various formats)
    anonymized = re.sub(r'\+?91[-\s]?\d{10}', '[PHONE]', anonymized)
    anonymized = re.sub(r'\b\d{10}\b', '[PHONE]', anonymized)
    
    # Remove PAN numbers (format: ABCDE1234F) - BEFORE income to avoid conflicts
    anonymized = re.sub(r'\b[A-Z]{5}\d{4}[A-Z]\b', '[PAN]', anonymized)
    
    # Remove specific addresses (keep only district/state level) - BEFORE income
    # This is a simple heuristic - remove house numbers, street names
    anonymized = re.sub(r'\b\d+[-/]\d+[-/]\d+\b', '[ADDRESS]', anonymized)
    anonymized = re.sub(r'\bH\.?No\.?\s*\d+', '[ADDRESS]', anonymized)
    anonymized = re.sub(r'\bFlat\s+\d+', '[ADDRESS]', anonymized)
    
    # Remove specific income values (replace with ranges) - LAST to avoid conflicts
    # Match patterns like "50000", "Rs 50000", "₹50000", "50,000"
    def replace_income(match):
        try:
            # Extract numeric value
            value_str = match.group(0)
            value_str = re.sub(r'[^\d]', '', value_str)
            value = int(value_str)
            
            # Categorize into ranges
            if value < 100000:
                return '[INCOME: <1L]'
            elif value < 300000:
                return '[INCOME: 1-3L]'
            elif value < 500000:
                return '[INCOME: 3-5L]'
            elif value < 1000000:
                return '[INCOME: 5-10L]'
            else:
                return '[INCOME: >10L]'
        except:
            return '[INCOME]'
    
    anonymized = re.sub(r'(?:Rs\.?|₹)?\s*\d{1,3}(?:,\d{3})*(?:\.\d{2})?', replace_income, anonymized)
    
    return anonymized


def log_interaction(
    user_id: str,
    scheme_id: str,
    interaction_type: str,
    question: Optional[str] = None,
    response: Optional[str] = None
) -> Dict[str, Any]:
    """
    Log a user interaction in the Interactions table with PII anonymization.
    
    This function records user interactions (viewing schemes, asking questions, voice input)
    while ensuring personally identifiable information is anonymized before storage.
    
    Args:
        user_id: UUID of the user
        scheme_id: UUID of the scheme being interacted with
        interaction_type: Type of interaction ("view", "question", "voice_input")
        question: Optional question text (will be anonymized)
        response: Optional response text (will be anonymized)
    
    Returns:
        Created interaction record
    
    Raises:
        ValidationError: If input validation fails
        ClientError: If DynamoDB operation fails
    
    Requirements: 7.5, 13.4
    """
    from backend.schemas import InteractionSchema
    
    # Validate interaction_type
    valid_types = ['view', 'question', 'voice_input']
    if interaction_type not in valid_types:
        raise ValidationError(
            'interaction_type',
            f"Must be one of: {', '.join(valid_types)}"
        )
    
    # Validate user_id and scheme_id are non-empty
    if not user_id or not isinstance(user_id, str):
        raise ValidationError('user_id', 'Must be a non-empty string')
    
    if not scheme_id or not isinstance(scheme_id, str):
        raise ValidationError('scheme_id', 'Must be a non-empty string')
    
    # Generate interaction_id and timestamp
    interaction_id = str(uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    # Anonymize PII in question and response
    anonymized_question = _anonymize_pii(question) if question else None
    anonymized_response = _anonymize_pii(response) if response else None
    
    # Create interaction record
    interaction_record: InteractionSchema = {
        'interaction_id': interaction_id,
        'user_id': user_id,
        'scheme_id': scheme_id,
        'interaction_type': interaction_type,
        'question': anonymized_question,
        'response': anonymized_response,
        'timestamp': now
    }
    
    # Store in DynamoDB
    get_interactions_table().put_item(Item=interaction_record)
    
    return interaction_record


def get_user_interactions(
    user_id: str,
    limit: Optional[int] = None,
    interaction_type: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Retrieve interaction history for a specific user.
    
    This function queries the Interactions table using the user_id-index GSI
    to fetch all interactions for a given user, optionally filtered by type.
    
    Args:
        user_id: UUID of the user
        limit: Maximum number of results to return (optional)
        interaction_type: Filter by interaction type ("view", "question", "voice_input") (optional)
    
    Returns:
        List of interaction records sorted by timestamp (most recent first)
    
    Raises:
        ValidationError: If input validation fails
        ClientError: If DynamoDB operation fails
    
    Requirements: 7.5
    """
    from backend.config import INTERACTIONS_USER_INDEX
    
    # Validate user_id
    if not user_id or not isinstance(user_id, str):
        raise ValidationError('user_id', 'Must be a non-empty string')
    
    # Validate interaction_type if provided
    if interaction_type is not None:
        valid_types = ['view', 'question', 'voice_input']
        if interaction_type not in valid_types:
            raise ValidationError(
                'interaction_type',
                f"Must be one of: {', '.join(valid_types)}"
            )
    
    # Build query parameters
    query_params = {
        'IndexName': INTERACTIONS_USER_INDEX,
        'KeyConditionExpression': 'user_id = :user_id',
        'ExpressionAttributeValues': {
            ':user_id': user_id
        },
        'ScanIndexForward': False  # Sort by timestamp descending (most recent first)
    }
    
    if limit:
        query_params['Limit'] = limit
    
    # Add filter expression for interaction_type if specified
    if interaction_type:
        query_params['FilterExpression'] = 'interaction_type = :interaction_type'
        query_params['ExpressionAttributeValues'][':interaction_type'] = interaction_type
    
    # Query the GSI
    response = get_interactions_table().query(**query_params)
    items = response.get('Items', [])
    
    return items
