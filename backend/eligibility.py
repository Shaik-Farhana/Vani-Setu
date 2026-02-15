"""
Eligibility Matching Engine for Vani-Setu Platform

This module implements rule-based eligibility filtering to match users with
government schemes based on demographic and socioeconomic criteria.

Requirements: 3.1, 3.4
"""

from typing import Dict, Any, Optional, List
from backend.schemas import UserSchema, EligibilityCriteriaSchema, ValidationConstants


def is_eligible(profile: UserSchema, criteria: EligibilityCriteriaSchema) -> bool:
    """
    Check if a user profile meets scheme eligibility criteria.
    
    This function performs rule-based filtering by checking all eligibility
    criteria including age, income, gender, geography, education, and occupation.
    
    Args:
        profile: User profile data containing demographic and socioeconomic information
        criteria: Scheme eligibility criteria to check against
    
    Returns:
        True if the user meets all eligibility criteria, False otherwise
    
    Requirements: 3.1, 3.4
    
    Algorithm:
        1. Check age range (if specified)
        2. Check income limit (if specified)
        3. Check gender match (if specified, handle "All")
        4. Check geography (state and districts, if specified)
        5. Check education level (if specified)
        6. Check occupation (if specified)
        
    Edge Cases:
        - Optional criteria (None values) are treated as "no restriction"
        - "All" gender criteria matches any gender
        - Empty geography means no geographic restrictions
        - Empty occupation list means no occupation restrictions
    """
    
    # Check age range
    age_min = criteria.get('age_min')
    if age_min is not None and profile['age'] < age_min:
        return False
    
    age_max = criteria.get('age_max')
    if age_max is not None and profile['age'] > age_max:
        return False
    
    # Check income limit
    income_max = criteria.get('income_max')
    if income_max is not None and profile['income'] > income_max:
        return False
    
    # Check gender
    gender_criteria = criteria.get('gender')
    if gender_criteria is not None and gender_criteria != "All":
        if profile['gender'] != gender_criteria:
            return False
    
    # Check geography
    geography = criteria.get('geography')
    if geography:
        # Check state restriction
        state_criteria = geography.get('state')
        if state_criteria is not None and profile['location']['state'] != state_criteria:
            return False
        
        # Check district restriction
        districts_criteria = geography.get('districts')
        if districts_criteria is not None and len(districts_criteria) > 0:
            if profile['location']['district'] not in districts_criteria:
                return False
    
    # Check education level
    education_min = criteria.get('education_min')
    if education_min is not None:
        if not meets_education_level(profile['education'], education_min):
            return False
    
    # Check occupation
    occupation_criteria = criteria.get('occupation')
    if occupation_criteria is not None and len(occupation_criteria) > 0:
        if profile['occupation'] not in occupation_criteria:
            return False
    
    return True


def meets_education_level(user_education: str, required_education: str) -> bool:
    """
    Check if user's education level meets the minimum required level.
    
    Education levels are ordered from lowest to highest:
    None < Primary < Secondary < Graduate < Postgraduate
    
    Args:
        user_education: User's education level
        required_education: Minimum required education level
    
    Returns:
        True if user's education meets or exceeds the requirement
    
    Examples:
        meets_education_level("Graduate", "Secondary") -> True
        meets_education_level("Primary", "Graduate") -> False
        meets_education_level("Graduate", "Graduate") -> True
    """
    education_hierarchy = {
        "None": 0,
        "Primary": 1,
        "Secondary": 2,
        "Graduate": 3,
        "Postgraduate": 4
    }
    
    user_level = education_hierarchy.get(user_education, 0)
    required_level = education_hierarchy.get(required_education, 0)
    
    return user_level >= required_level
