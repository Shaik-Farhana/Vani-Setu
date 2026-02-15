"""
Unit tests for eligibility matching engine

Tests the is_eligible() function with various criteria combinations
and edge cases.

Requirements: 3.1, 3.4
"""

import pytest
from backend.eligibility import is_eligible, meets_education_level
from backend.schemas import UserSchema, EligibilityCriteriaSchema


# ============================================================================
# Test Fixtures
# ============================================================================

@pytest.fixture
def base_user_profile() -> UserSchema:
    """Base user profile for testing"""
    return {
        'user_id': 'test-user-123',
        'age': 25,
        'gender': 'Female',
        'income': 300000,
        'location': {
            'state': 'Telangana',
            'district': 'Hyderabad'
        },
        'education': 'Graduate',
        'occupation': 'Student',
        'preferred_language': 'te',
        'created_at': '2024-01-01T00:00:00Z',
        'updated_at': '2024-01-01T00:00:00Z'
    }


# ============================================================================
# Age Criteria Tests
# ============================================================================

def test_eligible_within_age_range(base_user_profile):
    """User within age range should be eligible"""
    criteria: EligibilityCriteriaSchema = {
        'age_min': 18,
        'age_max': 35,
        'geography': {}
    }
    assert is_eligible(base_user_profile, criteria) is True


def test_ineligible_below_min_age(base_user_profile):
    """User below minimum age should be ineligible"""
    criteria: EligibilityCriteriaSchema = {
        'age_min': 30,
        'geography': {}
    }
    assert is_eligible(base_user_profile, criteria) is False


def test_ineligible_above_max_age(base_user_profile):
    """User above maximum age should be ineligible"""
    criteria: EligibilityCriteriaSchema = {
        'age_max': 20,
        'geography': {}
    }
    assert is_eligible(base_user_profile, criteria) is False


def test_eligible_at_exact_min_age(base_user_profile):
    """User at exact minimum age should be eligible"""
    criteria: EligibilityCriteriaSchema = {
        'age_min': 25,
        'geography': {}
    }
    assert is_eligible(base_user_profile, criteria) is True


def test_eligible_at_exact_max_age(base_user_profile):
    """User at exact maximum age should be eligible"""
    criteria: EligibilityCriteriaSchema = {
        'age_max': 25,
        'geography': {}
    }
    assert is_eligible(base_user_profile, criteria) is True


def test_eligible_no_age_criteria(base_user_profile):
    """User should be eligible when no age criteria specified"""
    criteria: EligibilityCriteriaSchema = {
        'geography': {}
    }
    assert is_eligible(base_user_profile, criteria) is True


# ============================================================================
# Income Criteria Tests
# ============================================================================

def test_eligible_below_income_max(base_user_profile):
    """User below income limit should be eligible"""
    criteria: EligibilityCriteriaSchema = {
        'income_max': 500000,
        'geography': {}
    }
    assert is_eligible(base_user_profile, criteria) is True


def test_ineligible_above_income_max(base_user_profile):
    """User above income limit should be ineligible"""
    criteria: EligibilityCriteriaSchema = {
        'income_max': 200000,
        'geography': {}
    }
    assert is_eligible(base_user_profile, criteria) is False


def test_eligible_at_exact_income_max(base_user_profile):
    """User at exact income limit should be eligible"""
    criteria: EligibilityCriteriaSchema = {
        'income_max': 300000,
        'geography': {}
    }
    assert is_eligible(base_user_profile, criteria) is True


def test_eligible_no_income_criteria(base_user_profile):
    """User should be eligible when no income criteria specified"""
    criteria: EligibilityCriteriaSchema = {
        'geography': {}
    }
    assert is_eligible(base_user_profile, criteria) is True


# ============================================================================
# Gender Criteria Tests
# ============================================================================

def test_eligible_matching_gender(base_user_profile):
    """User with matching gender should be eligible"""
    criteria: EligibilityCriteriaSchema = {
        'gender': 'Female',
        'geography': {}
    }
    assert is_eligible(base_user_profile, criteria) is True


def test_ineligible_non_matching_gender(base_user_profile):
    """User with non-matching gender should be ineligible"""
    criteria: EligibilityCriteriaSchema = {
        'gender': 'Male',
        'geography': {}
    }
    assert is_eligible(base_user_profile, criteria) is False


def test_eligible_all_gender_criteria(base_user_profile):
    """User should be eligible when gender criteria is 'All'"""
    criteria: EligibilityCriteriaSchema = {
        'gender': 'All',
        'geography': {}
    }
    assert is_eligible(base_user_profile, criteria) is True


def test_eligible_no_gender_criteria(base_user_profile):
    """User should be eligible when no gender criteria specified"""
    criteria: EligibilityCriteriaSchema = {
        'geography': {}
    }
    assert is_eligible(base_user_profile, criteria) is True


# ============================================================================
# Geography Criteria Tests
# ============================================================================

def test_eligible_matching_state(base_user_profile):
    """User in matching state should be eligible"""
    criteria: EligibilityCriteriaSchema = {
        'geography': {
            'state': 'Telangana'
        }
    }
    assert is_eligible(base_user_profile, criteria) is True


def test_ineligible_non_matching_state(base_user_profile):
    """User in non-matching state should be ineligible"""
    criteria: EligibilityCriteriaSchema = {
        'geography': {
            'state': 'Karnataka'
        }
    }
    assert is_eligible(base_user_profile, criteria) is False


def test_eligible_matching_district(base_user_profile):
    """User in matching district should be eligible"""
    criteria: EligibilityCriteriaSchema = {
        'geography': {
            'state': 'Telangana',
            'districts': ['Hyderabad', 'Warangal']
        }
    }
    assert is_eligible(base_user_profile, criteria) is True


def test_ineligible_non_matching_district(base_user_profile):
    """User in non-matching district should be ineligible"""
    criteria: EligibilityCriteriaSchema = {
        'geography': {
            'state': 'Telangana',
            'districts': ['Warangal', 'Nizamabad']
        }
    }
    assert is_eligible(base_user_profile, criteria) is False


def test_eligible_no_geography_criteria(base_user_profile):
    """User should be eligible when no geography criteria specified"""
    criteria: EligibilityCriteriaSchema = {
        'geography': {}
    }
    assert is_eligible(base_user_profile, criteria) is True


def test_eligible_empty_districts_list(base_user_profile):
    """User should be eligible when districts list is empty"""
    criteria: EligibilityCriteriaSchema = {
        'geography': {
            'state': 'Telangana',
            'districts': []
        }
    }
    assert is_eligible(base_user_profile, criteria) is True


def test_eligible_no_state_restriction(base_user_profile):
    """User should be eligible when no state restriction specified"""
    criteria: EligibilityCriteriaSchema = {
        'geography': {
            'districts': ['Hyderabad']
        }
    }
    assert is_eligible(base_user_profile, criteria) is True


# ============================================================================
# Education Criteria Tests
# ============================================================================

def test_eligible_meets_education_level(base_user_profile):
    """User meeting education requirement should be eligible"""
    criteria: EligibilityCriteriaSchema = {
        'education_min': 'Secondary',
        'geography': {}
    }
    assert is_eligible(base_user_profile, criteria) is True


def test_eligible_exceeds_education_level(base_user_profile):
    """User exceeding education requirement should be eligible"""
    criteria: EligibilityCriteriaSchema = {
        'education_min': 'Primary',
        'geography': {}
    }
    assert is_eligible(base_user_profile, criteria) is True


def test_ineligible_below_education_level(base_user_profile):
    """User below education requirement should be ineligible"""
    criteria: EligibilityCriteriaSchema = {
        'education_min': 'Postgraduate',
        'geography': {}
    }
    assert is_eligible(base_user_profile, criteria) is False


def test_eligible_exact_education_level(base_user_profile):
    """User at exact education requirement should be eligible"""
    criteria: EligibilityCriteriaSchema = {
        'education_min': 'Graduate',
        'geography': {}
    }
    assert is_eligible(base_user_profile, criteria) is True


def test_eligible_no_education_criteria(base_user_profile):
    """User should be eligible when no education criteria specified"""
    criteria: EligibilityCriteriaSchema = {
        'geography': {}
    }
    assert is_eligible(base_user_profile, criteria) is True


# ============================================================================
# Occupation Criteria Tests
# ============================================================================

def test_eligible_matching_occupation(base_user_profile):
    """User with matching occupation should be eligible"""
    criteria: EligibilityCriteriaSchema = {
        'occupation': ['Student', 'Unemployed'],
        'geography': {}
    }
    assert is_eligible(base_user_profile, criteria) is True


def test_ineligible_non_matching_occupation(base_user_profile):
    """User with non-matching occupation should be ineligible"""
    criteria: EligibilityCriteriaSchema = {
        'occupation': ['Farmer', 'Self-employed'],
        'geography': {}
    }
    assert is_eligible(base_user_profile, criteria) is False


def test_eligible_empty_occupation_list(base_user_profile):
    """User should be eligible when occupation list is empty"""
    criteria: EligibilityCriteriaSchema = {
        'occupation': [],
        'geography': {}
    }
    assert is_eligible(base_user_profile, criteria) is True


def test_eligible_no_occupation_criteria(base_user_profile):
    """User should be eligible when no occupation criteria specified"""
    criteria: EligibilityCriteriaSchema = {
        'geography': {}
    }
    assert is_eligible(base_user_profile, criteria) is True


# ============================================================================
# Combined Criteria Tests
# ============================================================================

def test_eligible_all_criteria_match(base_user_profile):
    """User matching all criteria should be eligible"""
    criteria: EligibilityCriteriaSchema = {
        'age_min': 18,
        'age_max': 35,
        'income_max': 500000,
        'gender': 'Female',
        'education_min': 'Secondary',
        'occupation': ['Student', 'Unemployed'],
        'geography': {
            'state': 'Telangana',
            'districts': ['Hyderabad', 'Warangal']
        }
    }
    assert is_eligible(base_user_profile, criteria) is True


def test_ineligible_one_criteria_fails(base_user_profile):
    """User failing one criteria should be ineligible"""
    criteria: EligibilityCriteriaSchema = {
        'age_min': 18,
        'age_max': 35,
        'income_max': 500000,
        'gender': 'Male',  # This doesn't match
        'education_min': 'Secondary',
        'occupation': ['Student', 'Unemployed'],
        'geography': {
            'state': 'Telangana',
            'districts': ['Hyderabad', 'Warangal']
        }
    }
    assert is_eligible(base_user_profile, criteria) is False


def test_eligible_empty_criteria():
    """User should be eligible when all criteria are empty/None"""
    profile: UserSchema = {
        'user_id': 'test-user-456',
        'age': 50,
        'gender': 'Male',
        'income': 1000000,
        'location': {
            'state': 'Karnataka',
            'district': 'Bangalore'
        },
        'education': 'None',
        'occupation': 'Farmer',
        'preferred_language': 'hi',
        'created_at': '2024-01-01T00:00:00Z',
        'updated_at': '2024-01-01T00:00:00Z'
    }
    
    criteria: EligibilityCriteriaSchema = {
        'geography': {}
    }
    assert is_eligible(profile, criteria) is True


# ============================================================================
# Education Level Helper Tests
# ============================================================================

def test_meets_education_level_equal():
    """Same education levels should meet requirement"""
    assert meets_education_level('Graduate', 'Graduate') is True


def test_meets_education_level_higher():
    """Higher education level should meet requirement"""
    assert meets_education_level('Postgraduate', 'Graduate') is True


def test_meets_education_level_lower():
    """Lower education level should not meet requirement"""
    assert meets_education_level('Primary', 'Graduate') is False


def test_meets_education_level_hierarchy():
    """Test complete education hierarchy"""
    assert meets_education_level('None', 'None') is True
    assert meets_education_level('Primary', 'None') is True
    assert meets_education_level('Secondary', 'Primary') is True
    assert meets_education_level('Graduate', 'Secondary') is True
    assert meets_education_level('Postgraduate', 'Graduate') is True
    
    assert meets_education_level('None', 'Primary') is False
    assert meets_education_level('Primary', 'Secondary') is False
    assert meets_education_level('Secondary', 'Graduate') is False
    assert meets_education_level('Graduate', 'Postgraduate') is False


# ============================================================================
# Edge Cases
# ============================================================================

def test_eligible_boundary_age_values():
    """Test boundary age values (0 and 120)"""
    profile: UserSchema = {
        'user_id': 'test-user-789',
        'age': 0,
        'gender': 'Male',
        'income': 0,
        'location': {'state': 'Test', 'district': 'Test'},
        'education': 'None',
        'occupation': 'None',
        'preferred_language': 'en',
        'created_at': '2024-01-01T00:00:00Z',
        'updated_at': '2024-01-01T00:00:00Z'
    }
    
    criteria: EligibilityCriteriaSchema = {
        'age_min': 0,
        'age_max': 120,
        'geography': {}
    }
    assert is_eligible(profile, criteria) is True


def test_eligible_zero_income():
    """User with zero income should be eligible for schemes with income limit"""
    profile: UserSchema = {
        'user_id': 'test-user-000',
        'age': 25,
        'gender': 'Female',
        'income': 0,
        'location': {'state': 'Test', 'district': 'Test'},
        'education': 'None',
        'occupation': 'Unemployed',
        'preferred_language': 'en',
        'created_at': '2024-01-01T00:00:00Z',
        'updated_at': '2024-01-01T00:00:00Z'
    }
    
    criteria: EligibilityCriteriaSchema = {
        'income_max': 100000,
        'geography': {}
    }
    assert is_eligible(profile, criteria) is True


def test_eligible_other_gender_with_all():
    """User with 'Other' gender should be eligible when criteria is 'All'"""
    profile: UserSchema = {
        'user_id': 'test-user-other',
        'age': 25,
        'gender': 'Other',
        'income': 300000,
        'location': {'state': 'Test', 'district': 'Test'},
        'education': 'Graduate',
        'occupation': 'Professional',
        'preferred_language': 'en',
        'created_at': '2024-01-01T00:00:00Z',
        'updated_at': '2024-01-01T00:00:00Z'
    }
    
    criteria: EligibilityCriteriaSchema = {
        'gender': 'All',
        'geography': {}
    }
    assert is_eligible(profile, criteria) is True
