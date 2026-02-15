"""
Unit tests for data access layer - Users table operations

Tests specific examples and edge cases for user CRUD operations.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timezone
from uuid import uuid4

from backend.data_access import (
    create_user,
    get_user,
    update_user,
    validate_user_profile,
    ValidationError
)


# ============================================================================
# Validation Tests
# ============================================================================

class TestValidateUserProfile:
    """Test user profile validation logic"""
    
    def test_valid_profile_passes(self):
        """Valid profile should not raise ValidationError"""
        profile = {
            'age': 25,
            'gender': 'Female',
            'income': 300000,
            'location': {'state': 'Telangana', 'district': 'Hyderabad'},
            'education': 'Graduate',
            'occupation': 'Student',
            'preferred_language': 'te'
        }
        # Should not raise
        validate_user_profile(profile)
    
    def test_missing_required_field_raises_error(self):
        """Missing required field should raise ValidationError"""
        profile = {
            'age': 25,
            'gender': 'Female',
            # Missing income
            'location': {'state': 'Telangana', 'district': 'Hyderabad'},
            'education': 'Graduate',
            'occupation': 'Student',
            'preferred_language': 'te'
        }
        with pytest.raises(ValidationError) as exc_info:
            validate_user_profile(profile)
        assert 'income' in str(exc_info.value)
    
    def test_age_below_minimum_raises_error(self):
        """Age below 0 should raise ValidationError"""
        profile = {
            'age': -1,
            'gender': 'Male',
            'income': 100000,
            'location': {'state': 'Karnataka', 'district': 'Bangalore'},
            'education': 'Secondary',
            'occupation': 'Worker',
            'preferred_language': 'hi'
        }
        with pytest.raises(ValidationError) as exc_info:
            validate_user_profile(profile)
        assert exc_info.value.field == 'age'
    
    def test_age_above_maximum_raises_error(self):
        """Age above 120 should raise ValidationError"""
        profile = {
            'age': 121,
            'gender': 'Male',
            'income': 100000,
            'location': {'state': 'Karnataka', 'district': 'Bangalore'},
            'education': 'Secondary',
            'occupation': 'Worker',
            'preferred_language': 'hi'
        }
        with pytest.raises(ValidationError) as exc_info:
            validate_user_profile(profile)
        assert exc_info.value.field == 'age'
    
    def test_invalid_gender_raises_error(self):
        """Invalid gender value should raise ValidationError"""
        profile = {
            'age': 30,
            'gender': 'Unknown',
            'income': 500000,
            'location': {'state': 'Maharashtra', 'district': 'Mumbai'},
            'education': 'Postgraduate',
            'occupation': 'Engineer',
            'preferred_language': 'en'
        }
        with pytest.raises(ValidationError) as exc_info:
            validate_user_profile(profile)
        assert exc_info.value.field == 'gender'
    
    def test_negative_income_raises_error(self):
        """Negative income should raise ValidationError"""
        profile = {
            'age': 25,
            'gender': 'Female',
            'income': -1000,
            'location': {'state': 'Telangana', 'district': 'Hyderabad'},
            'education': 'Graduate',
            'occupation': 'Student',
            'preferred_language': 'te'
        }
        with pytest.raises(ValidationError) as exc_info:
            validate_user_profile(profile)
        assert exc_info.value.field == 'income'
    
    def test_location_missing_state_raises_error(self):
        """Location without state should raise ValidationError"""
        profile = {
            'age': 25,
            'gender': 'Female',
            'income': 300000,
            'location': {'district': 'Hyderabad'},
            'education': 'Graduate',
            'occupation': 'Student',
            'preferred_language': 'te'
        }
        with pytest.raises(ValidationError) as exc_info:
            validate_user_profile(profile)
        assert exc_info.value.field == 'location'
    
    def test_location_missing_district_raises_error(self):
        """Location without district should raise ValidationError"""
        profile = {
            'age': 25,
            'gender': 'Female',
            'income': 300000,
            'location': {'state': 'Telangana'},
            'education': 'Graduate',
            'occupation': 'Student',
            'preferred_language': 'te'
        }
        with pytest.raises(ValidationError) as exc_info:
            validate_user_profile(profile)
        assert exc_info.value.field == 'location'
    
    def test_invalid_education_raises_error(self):
        """Invalid education level should raise ValidationError"""
        profile = {
            'age': 25,
            'gender': 'Female',
            'income': 300000,
            'location': {'state': 'Telangana', 'district': 'Hyderabad'},
            'education': 'PhD',
            'occupation': 'Student',
            'preferred_language': 'te'
        }
        with pytest.raises(ValidationError) as exc_info:
            validate_user_profile(profile)
        assert exc_info.value.field == 'education'
    
    def test_empty_occupation_raises_error(self):
        """Empty occupation string should raise ValidationError"""
        profile = {
            'age': 25,
            'gender': 'Female',
            'income': 300000,
            'location': {'state': 'Telangana', 'district': 'Hyderabad'},
            'education': 'Graduate',
            'occupation': '',
            'preferred_language': 'te'
        }
        with pytest.raises(ValidationError) as exc_info:
            validate_user_profile(profile)
        assert exc_info.value.field == 'occupation'
    
    def test_invalid_language_raises_error(self):
        """Invalid language code should raise ValidationError"""
        profile = {
            'age': 25,
            'gender': 'Female',
            'income': 300000,
            'location': {'state': 'Telangana', 'district': 'Hyderabad'},
            'education': 'Graduate',
            'occupation': 'Student',
            'preferred_language': 'fr'
        }
        with pytest.raises(ValidationError) as exc_info:
            validate_user_profile(profile)
        assert exc_info.value.field == 'preferred_language'
    
    def test_partial_update_validation_allows_missing_fields(self):
        """Partial update should allow missing fields"""
        partial_profile = {
            'age': 26,
            'income': 350000
        }
        # Should not raise
        validate_user_profile(partial_profile, is_update=True)


# ============================================================================
# Create User Tests
# ============================================================================

class TestCreateUser:
    """Test user creation functionality"""
    
    @patch('backend.data_access.get_users_table')
    def test_create_user_with_valid_data(self, mock_get_table):
        """Creating user with valid data should succeed"""
        mock_table = Mock()
        mock_table.put_item = Mock()
        mock_get_table.return_value = mock_table
        
        result = create_user(
            age=25,
            gender='Female',
            income=300000,
            location={'state': 'Telangana', 'district': 'Hyderabad'},
            education='Graduate',
            occupation='Student',
            preferred_language='te'
        )
        
        # Verify user_id was generated
        assert 'user_id' in result
        assert result['user_id'] is not None
        
        # Verify all fields are present
        assert result['age'] == 25
        assert result['gender'] == 'Female'
        assert result['income'] == 300000
        assert result['location'] == {'state': 'Telangana', 'district': 'Hyderabad'}
        assert result['education'] == 'Graduate'
        assert result['occupation'] == 'Student'
        assert result['preferred_language'] == 'te'
        
        # Verify timestamps were added
        assert 'created_at' in result
        assert 'updated_at' in result
        
        # Verify DynamoDB was called
        mock_table.put_item.assert_called_once()
    
    @patch('backend.data_access.get_users_table')
    def test_create_user_with_invalid_age_raises_error(self, mock_get_table):
        """Creating user with invalid age should raise ValidationError"""
        mock_table = Mock()
        mock_get_table.return_value = mock_table
        with pytest.raises(ValidationError):
            create_user(
                age=150,
                gender='Male',
                income=100000,
                location={'state': 'Karnataka', 'district': 'Bangalore'},
                education='Secondary',
                occupation='Worker',
                preferred_language='hi'
            )
        
        # DynamoDB should not be called
        mock_table.put_item.assert_not_called()
    
    @patch('backend.data_access.get_users_table')
    def test_create_user_with_missing_location_district_raises_error(self, mock_get_table):
        """Creating user with incomplete location should raise ValidationError"""
        mock_table = Mock()
        mock_get_table.return_value = mock_table
        with pytest.raises(ValidationError):
            create_user(
                age=30,
                gender='Other',
                income=500000,
                location={'state': 'Maharashtra'},  # Missing district
                education='Postgraduate',
                occupation='Engineer',
                preferred_language='en'
            )
        
        mock_table.put_item.assert_not_called()


# ============================================================================
# Get User Tests
# ============================================================================

class TestGetUser:
    """Test user retrieval functionality"""
    
    @patch('backend.data_access.get_users_table')
    def test_get_existing_user_returns_profile(self, mock_get_table):
        """Getting existing user should return profile"""
        user_id = str(uuid4())
        expected_user = {
            'user_id': user_id,
            'age': 25,
            'gender': 'Female',
            'income': 300000,
            'location': {'state': 'Telangana', 'district': 'Hyderabad'},
            'education': 'Graduate',
            'occupation': 'Student',
            'preferred_language': 'te',
            'created_at': '2024-01-01T00:00:00Z',
            'updated_at': '2024-01-01T00:00:00Z'
        }
        
        mock_table = Mock()
        mock_table.get_item = Mock(return_value={'Item': expected_user})
        mock_get_table.return_value = mock_table
        
        result = get_user(user_id)
        
        assert result == expected_user
        mock_table.get_item.assert_called_once_with(Key={'user_id': user_id})
    
    @patch('backend.data_access.get_users_table')
    def test_get_nonexistent_user_returns_none(self, mock_get_table):
        """Getting non-existent user should return None"""
        user_id = str(uuid4())
        mock_table = Mock()
        mock_table.get_item = Mock(return_value={})
        mock_get_table.return_value = mock_table
        
        result = get_user(user_id)
        
        assert result is None


# ============================================================================
# Update User Tests
# ============================================================================

class TestUpdateUser:
    """Test user update functionality"""
    
    @patch('backend.data_access.get_users_table')
    @patch('backend.data_access.get_user')
    def test_update_user_with_valid_data(self, mock_get_user, mock_get_table):
        """Updating user with valid data should succeed"""
        user_id = str(uuid4())
        existing_user = {
            'user_id': user_id,
            'age': 25,
            'gender': 'Female',
            'income': 300000,
            'location': {'state': 'Telangana', 'district': 'Hyderabad'},
            'education': 'Graduate',
            'occupation': 'Student',
            'preferred_language': 'te',
            'created_at': '2024-01-01T00:00:00Z',
            'updated_at': '2024-01-01T00:00:00Z'
        }
        
        updated_user = existing_user.copy()
        updated_user['age'] = 26
        updated_user['income'] = 350000
        updated_user['updated_at'] = '2024-01-15T00:00:00Z'
        
        mock_get_user.return_value = existing_user
        mock_table = Mock()
        mock_table.update_item = Mock(return_value={'Attributes': updated_user})
        mock_get_table.return_value = mock_table
        
        result = update_user(user_id, age=26, income=350000)
        
        assert result['age'] == 26
        assert result['income'] == 350000
        assert result['updated_at'] != existing_user['updated_at']
        
        # Verify update_item was called
        mock_table.update_item.assert_called_once()
    
    @patch('backend.data_access.get_user')
    def test_update_nonexistent_user_raises_error(self, mock_get_user):
        """Updating non-existent user should raise ValueError"""
        user_id = str(uuid4())
        mock_get_user.return_value = None
        
        with pytest.raises(ValueError) as exc_info:
            update_user(user_id, age=26)
        
        assert 'not found' in str(exc_info.value)
    
    @patch('backend.data_access.get_users_table')
    @patch('backend.data_access.get_user')
    def test_update_user_with_invalid_data_raises_error(self, mock_get_user, mock_get_table):
        """Updating user with invalid data should raise ValidationError"""
        user_id = str(uuid4())
        existing_user = {
            'user_id': user_id,
            'age': 25,
            'gender': 'Female',
            'income': 300000,
            'location': {'state': 'Telangana', 'district': 'Hyderabad'},
            'education': 'Graduate',
            'occupation': 'Student',
            'preferred_language': 'te',
            'created_at': '2024-01-01T00:00:00Z',
            'updated_at': '2024-01-01T00:00:00Z'
        }
        
        mock_get_user.return_value = existing_user
        mock_table = Mock()
        mock_get_table.return_value = mock_table
        
        with pytest.raises(ValidationError):
            update_user(user_id, age=150)
        
        # DynamoDB should not be called
        mock_table.update_item.assert_not_called()
    
    @patch('backend.data_access.get_users_table')
    @patch('backend.data_access.get_user')
    def test_update_user_partial_fields(self, mock_get_user, mock_get_table):
        """Updating only some fields should preserve others"""
        user_id = str(uuid4())
        existing_user = {
            'user_id': user_id,
            'age': 25,
            'gender': 'Female',
            'income': 300000,
            'location': {'state': 'Telangana', 'district': 'Hyderabad'},
            'education': 'Graduate',
            'occupation': 'Student',
            'preferred_language': 'te',
            'created_at': '2024-01-01T00:00:00Z',
            'updated_at': '2024-01-01T00:00:00Z'
        }
        
        updated_user = existing_user.copy()
        updated_user['preferred_language'] = 'hi'
        updated_user['updated_at'] = '2024-01-15T00:00:00Z'
        
        mock_get_user.return_value = existing_user
        mock_table = Mock()
        mock_table.update_item = Mock(return_value={'Attributes': updated_user})
        mock_get_table.return_value = mock_table
        
        result = update_user(user_id, preferred_language='hi')
        
        # Only language should change
        assert result['preferred_language'] == 'hi'
        assert result['age'] == 25  # Unchanged
        assert result['gender'] == 'Female'  # Unchanged
        assert result['income'] == 300000  # Unchanged



# ============================================================================
# Scheme Validation Tests
# ============================================================================

from backend.data_access import (
    create_scheme,
    get_scheme,
    update_scheme,
    query_schemes_by_deadline,
    query_schemes_by_geography,
    validate_scheme_data
)


class TestValidateSchemeData:
    """Test scheme data validation logic"""
    
    def test_valid_scheme_passes(self):
        """Valid scheme should not raise ValidationError"""
        scheme = {
            'name': 'Test Scheme',
            'description': 'A test government scheme',
            'deadline': '2024-12-31T23:59:59Z',
            'eligibility_criteria': {
                'age_min': 18,
                'age_max': 60,
                'income_max': 500000,
                'gender': 'All',
                'geography': {'state': 'Telangana', 'districts': ['Hyderabad']}
            },
            'required_documents': ['Aadhaar', 'Income Certificate'],
            'benefits': 'Financial assistance',
            'application_process': 'Apply online',
            'source_url': 'https://example.gov.in/scheme'
        }
        # Should not raise
        validate_scheme_data(scheme)
    
    def test_missing_required_field_raises_error(self):
        """Missing required field should raise ValidationError"""
        scheme = {
            'name': 'Test Scheme',
            'description': 'A test government scheme',
            # Missing deadline
            'eligibility_criteria': {},
            'required_documents': [],
            'benefits': 'Financial assistance',
            'application_process': 'Apply online',
            'source_url': 'https://example.gov.in/scheme'
        }
        with pytest.raises(ValidationError) as exc_info:
            validate_scheme_data(scheme)
        assert 'deadline' in str(exc_info.value)
    
    def test_invalid_deadline_format_raises_error(self):
        """Invalid deadline format should raise ValidationError"""
        scheme = {
            'name': 'Test Scheme',
            'description': 'A test government scheme',
            'deadline': 'not-a-date',
            'eligibility_criteria': {},
            'required_documents': [],
            'benefits': 'Financial assistance',
            'application_process': 'Apply online',
            'source_url': 'https://example.gov.in/scheme'
        }
        with pytest.raises(ValidationError) as exc_info:
            validate_scheme_data(scheme)
        assert exc_info.value.field == 'deadline'
    
    def test_age_min_greater_than_age_max_raises_error(self):
        """age_min > age_max should raise ValidationError"""
        scheme = {
            'name': 'Test Scheme',
            'description': 'A test government scheme',
            'deadline': '2024-12-31T23:59:59Z',
            'eligibility_criteria': {
                'age_min': 60,
                'age_max': 18
            },
            'required_documents': [],
            'benefits': 'Financial assistance',
            'application_process': 'Apply online',
            'source_url': 'https://example.gov.in/scheme'
        }
        with pytest.raises(ValidationError) as exc_info:
            validate_scheme_data(scheme)
        assert 'age_min' in str(exc_info.value).lower()
    
    def test_invalid_gender_raises_error(self):
        """Invalid gender value should raise ValidationError"""
        scheme = {
            'name': 'Test Scheme',
            'description': 'A test government scheme',
            'deadline': '2024-12-31T23:59:59Z',
            'eligibility_criteria': {
                'gender': 'Unknown'
            },
            'required_documents': [],
            'benefits': 'Financial assistance',
            'application_process': 'Apply online',
            'source_url': 'https://example.gov.in/scheme'
        }
        with pytest.raises(ValidationError) as exc_info:
            validate_scheme_data(scheme)
        assert 'gender' in str(exc_info.value)
    
    def test_negative_income_max_raises_error(self):
        """Negative income_max should raise ValidationError"""
        scheme = {
            'name': 'Test Scheme',
            'description': 'A test government scheme',
            'deadline': '2024-12-31T23:59:59Z',
            'eligibility_criteria': {
                'income_max': -1000
            },
            'required_documents': [],
            'benefits': 'Financial assistance',
            'application_process': 'Apply online',
            'source_url': 'https://example.gov.in/scheme'
        }
        with pytest.raises(ValidationError) as exc_info:
            validate_scheme_data(scheme)
        assert 'income_max' in str(exc_info.value)
    
    def test_invalid_occupation_type_raises_error(self):
        """Occupation not as list should raise ValidationError"""
        scheme = {
            'name': 'Test Scheme',
            'description': 'A test government scheme',
            'deadline': '2024-12-31T23:59:59Z',
            'eligibility_criteria': {
                'occupation': 'Farmer'  # Should be a list
            },
            'required_documents': [],
            'benefits': 'Financial assistance',
            'application_process': 'Apply online',
            'source_url': 'https://example.gov.in/scheme'
        }
        with pytest.raises(ValidationError) as exc_info:
            validate_scheme_data(scheme)
        assert 'occupation' in str(exc_info.value)
    
    def test_partial_update_validation_allows_missing_fields(self):
        """Partial update should allow missing fields"""
        partial_scheme = {
            'name': 'Updated Scheme Name',
            'deadline': '2025-01-31T23:59:59Z'
        }
        # Should not raise
        validate_scheme_data(partial_scheme, is_update=True)


# ============================================================================
# Create Scheme Tests
# ============================================================================

class TestCreateScheme:
    """Test scheme creation functionality"""
    
    @patch('backend.data_access.get_schemes_table')
    def test_create_scheme_with_valid_data(self, mock_get_table):
        """Creating scheme with valid data should succeed"""
        mock_table = Mock()
        mock_table.put_item = Mock()
        mock_get_table.return_value = mock_table
        
        result = create_scheme(
            name='Test Scheme',
            description='A test government scheme for students',
            deadline='2024-12-31T23:59:59Z',
            eligibility_criteria={
                'age_min': 18,
                'age_max': 25,
                'income_max': 500000,
                'gender': 'All',
                'education_min': 'Secondary',
                'geography': {'state': 'Telangana', 'districts': ['Hyderabad', 'Warangal']}
            },
            required_documents=['Aadhaar', 'Income Certificate', 'Student ID'],
            benefits='Scholarship of Rs. 50,000 per year',
            application_process='Apply online at portal.gov.in',
            source_url='https://telangana.gov.in/schemes/student-scholarship'
        )
        
        # Verify scheme_id was generated
        assert 'scheme_id' in result
        assert result['scheme_id'] is not None
        
        # Verify all fields are present
        assert result['name'] == 'Test Scheme'
        assert result['description'] == 'A test government scheme for students'
        assert result['deadline'] == '2024-12-31T23:59:59Z'
        assert result['eligibility_criteria']['age_min'] == 18
        assert result['eligibility_criteria']['age_max'] == 25
        assert result['required_documents'] == ['Aadhaar', 'Income Certificate', 'Student ID']
        
        # Verify timestamp was added
        assert 'last_updated' in result
        
        # Verify DynamoDB was called
        mock_table.put_item.assert_called_once()
    
    @patch('backend.data_access.get_schemes_table')
    def test_create_scheme_with_invalid_deadline_raises_error(self, mock_get_table):
        """Creating scheme with invalid deadline should raise ValidationError"""
        mock_table = Mock()
        mock_get_table.return_value = mock_table
        
        with pytest.raises(ValidationError):
            create_scheme(
                name='Test Scheme',
                description='A test scheme',
                deadline='invalid-date',
                eligibility_criteria={},
                required_documents=[],
                benefits='Benefits',
                application_process='Process',
                source_url='https://example.gov.in'
            )
        
        # DynamoDB should not be called
        mock_table.put_item.assert_not_called()
    
    @patch('backend.data_access.get_schemes_table')
    def test_create_scheme_with_minimal_eligibility(self, mock_get_table):
        """Creating scheme with minimal eligibility criteria should succeed"""
        mock_table = Mock()
        mock_table.put_item = Mock()
        mock_get_table.return_value = mock_table
        
        result = create_scheme(
            name='Universal Scheme',
            description='Available to all citizens',
            deadline='2024-12-31T23:59:59Z',
            eligibility_criteria={},  # No restrictions
            required_documents=['Aadhaar'],
            benefits='Universal benefit',
            application_process='Apply online',
            source_url='https://example.gov.in/universal'
        )
        
        assert result['eligibility_criteria'] == {}
        mock_table.put_item.assert_called_once()


# ============================================================================
# Get Scheme Tests
# ============================================================================

class TestGetScheme:
    """Test scheme retrieval functionality"""
    
    @patch('backend.data_access.get_schemes_table')
    def test_get_existing_scheme_returns_data(self, mock_get_table):
        """Getting existing scheme should return scheme data"""
        scheme_id = str(uuid4())
        expected_scheme = {
            'scheme_id': scheme_id,
            'name': 'Test Scheme',
            'description': 'A test scheme',
            'deadline': '2024-12-31T23:59:59Z',
            'eligibility_criteria': {'age_min': 18},
            'required_documents': ['Aadhaar'],
            'benefits': 'Financial assistance',
            'application_process': 'Apply online',
            'source_url': 'https://example.gov.in',
            'last_updated': '2024-01-01T00:00:00Z'
        }
        
        mock_table = Mock()
        mock_table.get_item = Mock(return_value={'Item': expected_scheme})
        mock_get_table.return_value = mock_table
        
        result = get_scheme(scheme_id)
        
        assert result == expected_scheme
        mock_table.get_item.assert_called_once_with(Key={'scheme_id': scheme_id})
    
    @patch('backend.data_access.get_schemes_table')
    def test_get_nonexistent_scheme_returns_none(self, mock_get_table):
        """Getting non-existent scheme should return None"""
        scheme_id = str(uuid4())
        mock_table = Mock()
        mock_table.get_item = Mock(return_value={})
        mock_get_table.return_value = mock_table
        
        result = get_scheme(scheme_id)
        
        assert result is None


# ============================================================================
# Update Scheme Tests
# ============================================================================

class TestUpdateScheme:
    """Test scheme update functionality"""
    
    @patch('backend.data_access.get_schemes_table')
    @patch('backend.data_access.get_scheme')
    def test_update_scheme_with_valid_data(self, mock_get_scheme, mock_get_table):
        """Updating scheme with valid data should succeed"""
        scheme_id = str(uuid4())
        existing_scheme = {
            'scheme_id': scheme_id,
            'name': 'Old Name',
            'description': 'Old description',
            'deadline': '2024-12-31T23:59:59Z',
            'eligibility_criteria': {'age_min': 18},
            'required_documents': ['Aadhaar'],
            'benefits': 'Old benefits',
            'application_process': 'Old process',
            'source_url': 'https://example.gov.in',
            'last_updated': '2024-01-01T00:00:00Z'
        }
        
        updated_scheme = existing_scheme.copy()
        updated_scheme['name'] = 'New Name'
        updated_scheme['deadline'] = '2025-01-31T23:59:59Z'
        updated_scheme['last_updated'] = '2024-01-15T00:00:00Z'
        
        mock_get_scheme.return_value = existing_scheme
        mock_table = Mock()
        mock_table.update_item = Mock(return_value={'Attributes': updated_scheme})
        mock_get_table.return_value = mock_table
        
        result = update_scheme(scheme_id, name='New Name', deadline='2025-01-31T23:59:59Z')
        
        assert result['name'] == 'New Name'
        assert result['deadline'] == '2025-01-31T23:59:59Z'
        assert result['last_updated'] != existing_scheme['last_updated']
        
        # Verify update_item was called
        mock_table.update_item.assert_called_once()
    
    @patch('backend.data_access.get_scheme')
    def test_update_nonexistent_scheme_raises_error(self, mock_get_scheme):
        """Updating non-existent scheme should raise ValueError"""
        scheme_id = str(uuid4())
        mock_get_scheme.return_value = None
        
        with pytest.raises(ValueError) as exc_info:
            update_scheme(scheme_id, name='New Name')
        
        assert 'not found' in str(exc_info.value)
    
    @patch('backend.data_access.get_schemes_table')
    @patch('backend.data_access.get_scheme')
    def test_update_scheme_with_invalid_data_raises_error(self, mock_get_scheme, mock_get_table):
        """Updating scheme with invalid data should raise ValidationError"""
        scheme_id = str(uuid4())
        existing_scheme = {
            'scheme_id': scheme_id,
            'name': 'Test Scheme',
            'description': 'Description',
            'deadline': '2024-12-31T23:59:59Z',
            'eligibility_criteria': {},
            'required_documents': [],
            'benefits': 'Benefits',
            'application_process': 'Process',
            'source_url': 'https://example.gov.in',
            'last_updated': '2024-01-01T00:00:00Z'
        }
        
        mock_get_scheme.return_value = existing_scheme
        mock_table = Mock()
        mock_get_table.return_value = mock_table
        
        with pytest.raises(ValidationError):
            update_scheme(scheme_id, deadline='invalid-date')
        
        # DynamoDB should not be called
        mock_table.update_item.assert_not_called()


# ============================================================================
# Query Schemes Tests
# ============================================================================

class TestQuerySchemesByDeadline:
    """Test querying schemes by deadline"""
    
    @patch('backend.data_access.get_schemes_table')
    def test_query_all_schemes_returns_sorted_by_deadline(self, mock_get_table):
        """Querying all schemes should return them sorted by deadline"""
        schemes = [
            {'scheme_id': '1', 'name': 'Scheme C', 'deadline': '2024-12-31T23:59:59Z'},
            {'scheme_id': '2', 'name': 'Scheme A', 'deadline': '2024-06-30T23:59:59Z'},
            {'scheme_id': '3', 'name': 'Scheme B', 'deadline': '2024-09-30T23:59:59Z'}
        ]
        
        mock_table = Mock()
        mock_table.scan = Mock(return_value={'Items': schemes})
        mock_get_table.return_value = mock_table
        
        result = query_schemes_by_deadline()
        
        # Should be sorted by deadline
        assert len(result) == 3
        assert result[0]['name'] == 'Scheme A'  # Earliest deadline
        assert result[1]['name'] == 'Scheme B'
        assert result[2]['name'] == 'Scheme C'  # Latest deadline
    
    @patch('backend.data_access.get_schemes_table')
    def test_query_schemes_with_date_range(self, mock_get_table):
        """Querying schemes with date range should filter correctly"""
        # Only return schemes that match the filter (simulating DynamoDB filter)
        filtered_schemes = [
            {'scheme_id': '2', 'name': 'Scheme B', 'deadline': '2024-09-30T23:59:59Z'}
        ]
        
        mock_table = Mock()
        mock_table.scan = Mock(return_value={'Items': filtered_schemes})
        mock_get_table.return_value = mock_table
        
        result = query_schemes_by_deadline(
            start_date='2024-07-01T00:00:00Z',
            end_date='2024-12-01T00:00:00Z'
        )
        
        # Should only include Scheme B (within range)
        assert len(result) == 1
        assert result[0]['name'] == 'Scheme B'


class TestQuerySchemesByGeography:
    """Test querying schemes by geography"""
    
    @patch('backend.data_access.get_schemes_table')
    def test_query_schemes_by_state(self, mock_get_table):
        """Querying schemes by state should return matching schemes"""
        schemes = [
            {
                'scheme_id': '1',
                'name': 'Telangana Scheme',
                'eligibility_criteria': {
                    'geography': {'state': 'Telangana', 'districts': ['Hyderabad']}
                }
            },
            {
                'scheme_id': '2',
                'name': 'Karnataka Scheme',
                'eligibility_criteria': {
                    'geography': {'state': 'Karnataka', 'districts': ['Bangalore']}
                }
            },
            {
                'scheme_id': '3',
                'name': 'Universal Scheme',
                'eligibility_criteria': {}  # No geography restriction
            }
        ]
        
        mock_table = Mock()
        mock_table.scan = Mock(return_value={'Items': schemes})
        mock_get_table.return_value = mock_table
        
        result = query_schemes_by_geography(state='Telangana')
        
        # Should include Telangana Scheme and Universal Scheme
        assert len(result) == 2
        scheme_names = [s['name'] for s in result]
        assert 'Telangana Scheme' in scheme_names
        assert 'Universal Scheme' in scheme_names
    
    @patch('backend.data_access.get_schemes_table')
    def test_query_schemes_by_state_and_district(self, mock_get_table):
        """Querying schemes by state and district should filter correctly"""
        schemes = [
            {
                'scheme_id': '1',
                'name': 'Hyderabad Scheme',
                'eligibility_criteria': {
                    'geography': {'state': 'Telangana', 'districts': ['Hyderabad']}
                }
            },
            {
                'scheme_id': '2',
                'name': 'Warangal Scheme',
                'eligibility_criteria': {
                    'geography': {'state': 'Telangana', 'districts': ['Warangal']}
                }
            },
            {
                'scheme_id': '3',
                'name': 'All Telangana Scheme',
                'eligibility_criteria': {
                    'geography': {'state': 'Telangana'}  # No district restriction
                }
            }
        ]
        
        mock_table = Mock()
        mock_table.scan = Mock(return_value={'Items': schemes})
        mock_get_table.return_value = mock_table
        
        result = query_schemes_by_geography(state='Telangana', district='Hyderabad')
        
        # Should include Hyderabad Scheme and All Telangana Scheme
        assert len(result) == 2
        scheme_names = [s['name'] for s in result]
        assert 'Hyderabad Scheme' in scheme_names
        assert 'All Telangana Scheme' in scheme_names



# ============================================================================
# SchemeSummaries Table Tests
# ============================================================================

from backend.data_access import (
    cache_summary,
    get_cached_summary,
    invalidate_cache
)


class TestCacheSummary:
    """Test caching scheme summaries"""
    
    @patch('backend.data_access.get_summaries_table')
    def test_cache_summary_with_valid_data(self, mock_get_table):
        """Caching summary with valid data should succeed"""
        mock_table = Mock()
        mock_table.put_item = Mock()
        mock_get_table.return_value = mock_table
        
        scheme_id = str(uuid4())
        scheme_version = '2024-01-01T00:00:00Z'
        
        result = cache_summary(
            scheme_id=scheme_id,
            language='te',
            simplified_description='Simple description in Telugu',
            simplified_benefits='Simple benefits in Telugu',
            simplified_process='Simple process in Telugu',
            scheme_version=scheme_version,
            ttl_days=30
        )
        
        # Verify summary_id is composite key
        assert result['summary_id'] == f"{scheme_id}#te"
        assert result['scheme_id'] == scheme_id
        assert result['language'] == 'te'
        assert result['simplified_description'] == 'Simple description in Telugu'
        assert result['simplified_benefits'] == 'Simple benefits in Telugu'
        assert result['simplified_process'] == 'Simple process in Telugu'
        assert result['scheme_version'] == scheme_version
        
        # Verify timestamps
        assert 'generated_at' in result
        assert 'ttl' in result
        assert isinstance(result['ttl'], int)
        
        # Verify DynamoDB was called
        mock_table.put_item.assert_called_once()
    
    @patch('backend.data_access.get_summaries_table')
    def test_cache_summary_with_default_ttl(self, mock_get_table):
        """Caching summary without ttl_days should use default"""
        mock_table = Mock()
        mock_table.put_item = Mock()
        mock_get_table.return_value = mock_table
        
        scheme_id = str(uuid4())
        
        result = cache_summary(
            scheme_id=scheme_id,
            language='hi',
            simplified_description='Simple description in Hindi',
            simplified_benefits='Simple benefits in Hindi',
            simplified_process='Simple process in Hindi',
            scheme_version='2024-01-01T00:00:00Z'
            # No ttl_days specified
        )
        
        # Should have TTL set
        assert 'ttl' in result
        assert isinstance(result['ttl'], int)
        
        mock_table.put_item.assert_called_once()
    
    @patch('backend.data_access.get_summaries_table')
    def test_cache_summary_with_invalid_language_raises_error(self, mock_get_table):
        """Caching summary with invalid language should raise ValidationError"""
        mock_table = Mock()
        mock_get_table.return_value = mock_table
        
        with pytest.raises(ValidationError) as exc_info:
            cache_summary(
                scheme_id=str(uuid4()),
                language='fr',  # Invalid language
                simplified_description='Description',
                simplified_benefits='Benefits',
                simplified_process='Process',
                scheme_version='2024-01-01T00:00:00Z'
            )
        
        assert exc_info.value.field == 'language'
        mock_table.put_item.assert_not_called()
    
    @patch('backend.data_access.get_summaries_table')
    def test_cache_summary_with_empty_description_raises_error(self, mock_get_table):
        """Caching summary with empty description should raise ValidationError"""
        mock_table = Mock()
        mock_get_table.return_value = mock_table
        
        with pytest.raises(ValidationError) as exc_info:
            cache_summary(
                scheme_id=str(uuid4()),
                language='en',
                simplified_description='',  # Empty
                simplified_benefits='Benefits',
                simplified_process='Process',
                scheme_version='2024-01-01T00:00:00Z'
            )
        
        assert exc_info.value.field == 'simplified_description'
        mock_table.put_item.assert_not_called()
    
    @patch('backend.data_access.get_summaries_table')
    def test_cache_summary_for_all_languages(self, mock_get_table):
        """Caching summaries for all supported languages should work"""
        mock_table = Mock()
        mock_table.put_item = Mock()
        mock_get_table.return_value = mock_table
        
        scheme_id = str(uuid4())
        languages = ['te', 'hi', 'en']
        
        for lang in languages:
            result = cache_summary(
                scheme_id=scheme_id,
                language=lang,
                simplified_description=f'Description in {lang}',
                simplified_benefits=f'Benefits in {lang}',
                simplified_process=f'Process in {lang}',
                scheme_version='2024-01-01T00:00:00Z'
            )
            
            assert result['summary_id'] == f"{scheme_id}#{lang}"
            assert result['language'] == lang
        
        # Should be called once per language
        assert mock_table.put_item.call_count == 3


class TestGetCachedSummary:
    """Test retrieving cached summaries"""
    
    @patch('backend.data_access.get_summaries_table')
    def test_get_existing_cached_summary(self, mock_get_table):
        """Getting existing cached summary should return it"""
        scheme_id = str(uuid4())
        summary_id = f"{scheme_id}#te"
        
        # Mock current time for TTL check
        current_time = datetime.now(timezone.utc)
        ttl_timestamp = int(current_time.timestamp()) + 86400  # 1 day in future
        
        cached_summary = {
            'summary_id': summary_id,
            'scheme_id': scheme_id,
            'language': 'te',
            'simplified_description': 'Cached description',
            'simplified_benefits': 'Cached benefits',
            'simplified_process': 'Cached process',
            'generated_at': '2024-01-01T00:00:00Z',
            'scheme_version': '2024-01-01T00:00:00Z',
            'ttl': ttl_timestamp
        }
        
        mock_table = Mock()
        mock_table.get_item = Mock(return_value={'Item': cached_summary})
        mock_get_table.return_value = mock_table
        
        result = get_cached_summary(scheme_id, 'te')
        
        assert result == cached_summary
        mock_table.get_item.assert_called_once_with(Key={'summary_id': summary_id})
    
    @patch('backend.data_access.get_summaries_table')
    def test_get_nonexistent_cached_summary_returns_none(self, mock_get_table):
        """Getting non-existent cached summary should return None"""
        scheme_id = str(uuid4())
        
        mock_table = Mock()
        mock_table.get_item = Mock(return_value={})
        mock_get_table.return_value = mock_table
        
        result = get_cached_summary(scheme_id, 'hi')
        
        assert result is None
    
    @patch('backend.data_access.get_summaries_table')
    def test_get_cached_summary_with_stale_version_returns_none(self, mock_get_table):
        """Getting cached summary with mismatched version should return None"""
        scheme_id = str(uuid4())
        summary_id = f"{scheme_id}#en"
        
        current_time = datetime.now(timezone.utc)
        ttl_timestamp = int(current_time.timestamp()) + 86400
        
        cached_summary = {
            'summary_id': summary_id,
            'scheme_id': scheme_id,
            'language': 'en',
            'simplified_description': 'Old cached description',
            'simplified_benefits': 'Old cached benefits',
            'simplified_process': 'Old cached process',
            'generated_at': '2024-01-01T00:00:00Z',
            'scheme_version': '2024-01-01T00:00:00Z',  # Old version
            'ttl': ttl_timestamp
        }
        
        mock_table = Mock()
        mock_table.get_item = Mock(return_value={'Item': cached_summary})
        mock_get_table.return_value = mock_table
        
        # Request with newer scheme version
        result = get_cached_summary(scheme_id, 'en', scheme_version='2024-01-15T00:00:00Z')
        
        # Should return None because version mismatch
        assert result is None
    
    @patch('backend.data_access.get_summaries_table')
    def test_get_cached_summary_with_matching_version_returns_cache(self, mock_get_table):
        """Getting cached summary with matching version should return it"""
        scheme_id = str(uuid4())
        summary_id = f"{scheme_id}#te"
        scheme_version = '2024-01-01T00:00:00Z'
        
        current_time = datetime.now(timezone.utc)
        ttl_timestamp = int(current_time.timestamp()) + 86400
        
        cached_summary = {
            'summary_id': summary_id,
            'scheme_id': scheme_id,
            'language': 'te',
            'simplified_description': 'Cached description',
            'simplified_benefits': 'Cached benefits',
            'simplified_process': 'Cached process',
            'generated_at': '2024-01-01T00:00:00Z',
            'scheme_version': scheme_version,
            'ttl': ttl_timestamp
        }
        
        mock_table = Mock()
        mock_table.get_item = Mock(return_value={'Item': cached_summary})
        mock_get_table.return_value = mock_table
        
        result = get_cached_summary(scheme_id, 'te', scheme_version=scheme_version)
        
        assert result == cached_summary
    
    @patch('backend.data_access.get_summaries_table')
    def test_get_cached_summary_with_expired_ttl_returns_none(self, mock_get_table):
        """Getting cached summary with expired TTL should return None"""
        scheme_id = str(uuid4())
        summary_id = f"{scheme_id}#hi"
        
        # TTL in the past (expired)
        current_time = datetime.now(timezone.utc)
        ttl_timestamp = int(current_time.timestamp()) - 86400  # 1 day ago
        
        cached_summary = {
            'summary_id': summary_id,
            'scheme_id': scheme_id,
            'language': 'hi',
            'simplified_description': 'Expired cached description',
            'simplified_benefits': 'Expired cached benefits',
            'simplified_process': 'Expired cached process',
            'generated_at': '2024-01-01T00:00:00Z',
            'scheme_version': '2024-01-01T00:00:00Z',
            'ttl': ttl_timestamp
        }
        
        mock_table = Mock()
        mock_table.get_item = Mock(return_value={'Item': cached_summary})
        mock_get_table.return_value = mock_table
        
        result = get_cached_summary(scheme_id, 'hi')
        
        # Should return None because TTL expired
        assert result is None
    
    def test_get_cached_summary_with_invalid_language_raises_error(self):
        """Getting cached summary with invalid language should raise ValidationError"""
        with pytest.raises(ValidationError) as exc_info:
            get_cached_summary(str(uuid4()), 'fr')
        
        assert exc_info.value.field == 'language'


class TestInvalidateCache:
    """Test cache invalidation"""
    
    @patch('backend.data_access.get_summaries_table')
    def test_invalidate_cache_for_specific_language(self, mock_get_table):
        """Invalidating cache for specific language should delete that entry"""
        mock_table = Mock()
        mock_table.delete_item = Mock()
        mock_get_table.return_value = mock_table
        
        scheme_id = str(uuid4())
        
        result = invalidate_cache(scheme_id, language='te')
        
        # Should delete one entry
        assert result == 1
        mock_table.delete_item.assert_called_once_with(
            Key={'summary_id': f"{scheme_id}#te"}
        )
    
    @patch('backend.data_access.get_summaries_table')
    def test_invalidate_cache_for_all_languages(self, mock_get_table):
        """Invalidating cache without language should delete all language entries"""
        mock_table = Mock()
        mock_table.delete_item = Mock()
        mock_get_table.return_value = mock_table
        
        scheme_id = str(uuid4())
        
        result = invalidate_cache(scheme_id)
        
        # Should delete entries for all 3 languages
        assert result == 3
        assert mock_table.delete_item.call_count == 3
        
        # Verify all languages were deleted
        call_args_list = [call[1]['Key']['summary_id'] for call in mock_table.delete_item.call_args_list]
        assert f"{scheme_id}#te" in call_args_list
        assert f"{scheme_id}#hi" in call_args_list
        assert f"{scheme_id}#en" in call_args_list
    
    @patch('backend.data_access.get_summaries_table')
    def test_invalidate_cache_handles_nonexistent_entries(self, mock_get_table):
        """Invalidating cache for non-existent entries should not raise error"""
        from botocore.exceptions import ClientError
        
        # Simulate ResourceNotFoundException
        error_response = {'Error': {'Code': 'ResourceNotFoundException'}}
        mock_table = Mock()
        mock_table.delete_item = Mock(side_effect=ClientError(error_response, 'DeleteItem'))
        mock_get_table.return_value = mock_table
        
        scheme_id = str(uuid4())
        
        # Should not raise error, just return 0
        result = invalidate_cache(scheme_id, language='te')
        
        assert result == 0
    
    def test_invalidate_cache_with_invalid_language_raises_error(self):
        """Invalidating cache with invalid language should raise ValidationError"""
        with pytest.raises(ValidationError) as exc_info:
            invalidate_cache(str(uuid4()), language='fr')
        
        assert exc_info.value.field == 'language'
    
    @patch('backend.data_access.get_summaries_table')
    def test_invalidate_cache_after_scheme_update(self, mock_get_table):
        """After scheme update, cache should be invalidated for all languages"""
        mock_table = Mock()
        mock_table.delete_item = Mock()
        mock_get_table.return_value = mock_table
        
        scheme_id = str(uuid4())
        
        # Simulate scheme update workflow
        # 1. Update scheme (not shown here)
        # 2. Invalidate all cached summaries
        deleted_count = invalidate_cache(scheme_id)
        
        # Should invalidate all language caches
        assert deleted_count == 3
        assert mock_table.delete_item.call_count == 3


# ============================================================================
# Interactions Table Tests
# ============================================================================

from backend.data_access import (
    log_interaction,
    get_user_interactions,
    _anonymize_pii
)


class TestAnonymizePII:
    """Test PII anonymization functionality"""
    
    def test_anonymize_email_addresses(self):
        """Email addresses should be anonymized"""
        text = "Contact me at john.doe@example.com for details"
        result = _anonymize_pii(text)
        assert "[EMAIL]" in result
        assert "john.doe@example.com" not in result
    
    def test_anonymize_phone_numbers(self):
        """Phone numbers should be anonymized"""
        text = "Call me at +919876543210 or 9876543210"
        result = _anonymize_pii(text)
        assert "[PHONE]" in result
        assert "9876543210" not in result
    
    def test_anonymize_income_values(self):
        """Specific income values should be replaced with ranges"""
        text = "My income is Rs 50000 per month"
        result = _anonymize_pii(text)
        assert "[INCOME:" in result
        assert "50000" not in result
    
    def test_anonymize_aadhaar_numbers(self):
        """Aadhaar numbers should be anonymized"""
        text = "My Aadhaar is 1234 5678 9012"
        result = _anonymize_pii(text)
        assert "[AADHAAR]" in result
        assert "1234 5678 9012" not in result
    
    def test_anonymize_pan_numbers(self):
        """PAN numbers should be anonymized"""
        text = "My PAN is ABCDE1234F"
        result = _anonymize_pii(text)
        assert "[PAN]" in result
        assert "ABCDE1234F" not in result
    
    def test_anonymize_addresses(self):
        """Specific addresses should be anonymized"""
        text = "I live at H.No 123, Flat 4B"
        result = _anonymize_pii(text)
        assert "[ADDRESS]" in result
    
    def test_anonymize_none_returns_none(self):
        """None input should return None"""
        result = _anonymize_pii(None)
        assert result is None
    
    def test_anonymize_empty_string_returns_empty(self):
        """Empty string should return empty string"""
        result = _anonymize_pii("")
        assert result == ""
    
    def test_anonymize_text_without_pii_unchanged(self):
        """Text without PII should remain mostly unchanged"""
        text = "What are the eligibility criteria for this scheme?"
        result = _anonymize_pii(text)
        # Should contain the main question
        assert "eligibility" in result.lower()
        assert "scheme" in result.lower()
    
    def test_anonymize_multiple_pii_types(self):
        """Text with multiple PII types should anonymize all"""
        text = "Contact John at john@example.com or 9876543210. Income: Rs 75000. Aadhaar: 1234 5678 9012"
        result = _anonymize_pii(text)
        assert "[EMAIL]" in result
        assert "[PHONE]" in result
        assert "[INCOME:" in result
        assert "[AADHAAR]" in result
        assert "john@example.com" not in result
        assert "9876543210" not in result
        assert "75000" not in result


class TestLogInteraction:
    """Test logging user interactions"""
    
    @patch('backend.data_access.get_interactions_table')
    def test_log_view_interaction(self, mock_get_table):
        """Logging a view interaction should succeed"""
        mock_table = Mock()
        mock_table.put_item = Mock()
        mock_get_table.return_value = mock_table
        
        user_id = str(uuid4())
        scheme_id = str(uuid4())
        
        result = log_interaction(
            user_id=user_id,
            scheme_id=scheme_id,
            interaction_type='view'
        )
        
        # Verify interaction_id was generated
        assert 'interaction_id' in result
        assert result['interaction_id'] is not None
        
        # Verify all fields are present
        assert result['user_id'] == user_id
        assert result['scheme_id'] == scheme_id
        assert result['interaction_type'] == 'view'
        assert result['question'] is None
        assert result['response'] is None
        
        # Verify timestamp was added
        assert 'timestamp' in result
        
        # Verify DynamoDB was called
        mock_table.put_item.assert_called_once()
    
    @patch('backend.data_access.get_interactions_table')
    def test_log_question_interaction_with_pii_anonymization(self, mock_get_table):
        """Logging a question interaction should anonymize PII"""
        mock_table = Mock()
        mock_table.put_item = Mock()
        mock_get_table.return_value = mock_table
        
        user_id = str(uuid4())
        scheme_id = str(uuid4())
        
        # Question with PII
        question = "My email is john@example.com and income is Rs 50000. Am I eligible?"
        response = "Based on your income of Rs 50000, you are eligible."
        
        result = log_interaction(
            user_id=user_id,
            scheme_id=scheme_id,
            interaction_type='question',
            question=question,
            response=response
        )
        
        # Verify PII was anonymized
        assert result['question'] is not None
        assert "[EMAIL]" in result['question']
        assert "john@example.com" not in result['question']
        assert "[INCOME:" in result['question']
        
        assert result['response'] is not None
        assert "[INCOME:" in result['response']
        assert "50000" not in result['response']
        
        # Verify interaction type
        assert result['interaction_type'] == 'question'
        
        mock_table.put_item.assert_called_once()
    
    @patch('backend.data_access.get_interactions_table')
    def test_log_voice_input_interaction(self, mock_get_table):
        """Logging a voice input interaction should succeed"""
        mock_table = Mock()
        mock_table.put_item = Mock()
        mock_get_table.return_value = mock_table
        
        user_id = str(uuid4())
        scheme_id = str(uuid4())
        
        result = log_interaction(
            user_id=user_id,
            scheme_id=scheme_id,
            interaction_type='voice_input',
            question="What documents do I need?"
        )
        
        assert result['interaction_type'] == 'voice_input'
        assert result['question'] is not None
        
        mock_table.put_item.assert_called_once()
    
    @patch('backend.data_access.get_interactions_table')
    def test_log_interaction_with_invalid_type_raises_error(self, mock_get_table):
        """Logging interaction with invalid type should raise ValidationError"""
        mock_table = Mock()
        mock_get_table.return_value = mock_table
        
        with pytest.raises(ValidationError) as exc_info:
            log_interaction(
                user_id=str(uuid4()),
                scheme_id=str(uuid4()),
                interaction_type='invalid_type'
            )
        
        assert exc_info.value.field == 'interaction_type'
        mock_table.put_item.assert_not_called()
    
    @patch('backend.data_access.get_interactions_table')
    def test_log_interaction_with_empty_user_id_raises_error(self, mock_get_table):
        """Logging interaction with empty user_id should raise ValidationError"""
        mock_table = Mock()
        mock_get_table.return_value = mock_table
        
        with pytest.raises(ValidationError) as exc_info:
            log_interaction(
                user_id='',
                scheme_id=str(uuid4()),
                interaction_type='view'
            )
        
        assert exc_info.value.field == 'user_id'
        mock_table.put_item.assert_not_called()
    
    @patch('backend.data_access.get_interactions_table')
    def test_log_interaction_with_empty_scheme_id_raises_error(self, mock_get_table):
        """Logging interaction with empty scheme_id should raise ValidationError"""
        mock_table = Mock()
        mock_get_table.return_value = mock_table
        
        with pytest.raises(ValidationError) as exc_info:
            log_interaction(
                user_id=str(uuid4()),
                scheme_id='',
                interaction_type='view'
            )
        
        assert exc_info.value.field == 'scheme_id'
        mock_table.put_item.assert_not_called()
    
    @patch('backend.data_access.get_interactions_table')
    def test_log_interaction_preserves_non_pii_content(self, mock_get_table):
        """Logging interaction should preserve non-PII content"""
        mock_table = Mock()
        mock_table.put_item = Mock()
        mock_get_table.return_value = mock_table
        
        user_id = str(uuid4())
        scheme_id = str(uuid4())
        
        question = "What are the eligibility criteria for this scholarship scheme?"
        
        result = log_interaction(
            user_id=user_id,
            scheme_id=scheme_id,
            interaction_type='question',
            question=question
        )
        
        # Non-PII content should be preserved
        assert "eligibility" in result['question'].lower()
        assert "scholarship" in result['question'].lower()
        
        mock_table.put_item.assert_called_once()


class TestGetUserInteractions:
    """Test retrieving user interaction history"""
    
    @patch('backend.data_access.get_interactions_table')
    def test_get_all_user_interactions(self, mock_get_table):
        """Getting all interactions for a user should return sorted list"""
        user_id = str(uuid4())
        
        interactions = [
            {
                'interaction_id': str(uuid4()),
                'user_id': user_id,
                'scheme_id': str(uuid4()),
                'interaction_type': 'view',
                'timestamp': '2024-01-15T10:00:00Z'
            },
            {
                'interaction_id': str(uuid4()),
                'user_id': user_id,
                'scheme_id': str(uuid4()),
                'interaction_type': 'question',
                'question': 'What documents are needed?',
                'timestamp': '2024-01-15T11:00:00Z'
            }
        ]
        
        mock_table = Mock()
        mock_table.query = Mock(return_value={'Items': interactions})
        mock_get_table.return_value = mock_table
        
        result = get_user_interactions(user_id)
        
        assert len(result) == 2
        assert result == interactions
        
        # Verify query was called with correct parameters
        mock_table.query.assert_called_once()
        call_args = mock_table.query.call_args[1]
        assert 'IndexName' in call_args
        assert call_args['KeyConditionExpression'] == 'user_id = :user_id'
        assert call_args['ExpressionAttributeValues'][':user_id'] == user_id
        assert call_args['ScanIndexForward'] == False  # Most recent first
    
    @patch('backend.data_access.get_interactions_table')
    def test_get_user_interactions_with_limit(self, mock_get_table):
        """Getting interactions with limit should pass limit to query"""
        user_id = str(uuid4())
        
        interactions = [
            {
                'interaction_id': str(uuid4()),
                'user_id': user_id,
                'scheme_id': str(uuid4()),
                'interaction_type': 'view',
                'timestamp': '2024-01-15T10:00:00Z'
            }
        ]
        
        mock_table = Mock()
        mock_table.query = Mock(return_value={'Items': interactions})
        mock_get_table.return_value = mock_table
        
        result = get_user_interactions(user_id, limit=10)
        
        assert len(result) == 1
        
        # Verify limit was passed
        call_args = mock_table.query.call_args[1]
        assert call_args['Limit'] == 10
    
    @patch('backend.data_access.get_interactions_table')
    def test_get_user_interactions_filtered_by_type(self, mock_get_table):
        """Getting interactions filtered by type should add filter expression"""
        user_id = str(uuid4())
        
        interactions = [
            {
                'interaction_id': str(uuid4()),
                'user_id': user_id,
                'scheme_id': str(uuid4()),
                'interaction_type': 'question',
                'question': 'What documents are needed?',
                'timestamp': '2024-01-15T11:00:00Z'
            }
        ]
        
        mock_table = Mock()
        mock_table.query = Mock(return_value={'Items': interactions})
        mock_get_table.return_value = mock_table
        
        result = get_user_interactions(user_id, interaction_type='question')
        
        assert len(result) == 1
        assert result[0]['interaction_type'] == 'question'
        
        # Verify filter expression was added
        call_args = mock_table.query.call_args[1]
        assert 'FilterExpression' in call_args
        assert call_args['FilterExpression'] == 'interaction_type = :interaction_type'
        assert call_args['ExpressionAttributeValues'][':interaction_type'] == 'question'
    
    @patch('backend.data_access.get_interactions_table')
    def test_get_user_interactions_empty_list(self, mock_get_table):
        """Getting interactions for user with no history should return empty list"""
        user_id = str(uuid4())
        
        mock_table = Mock()
        mock_table.query = Mock(return_value={'Items': []})
        mock_get_table.return_value = mock_table
        
        result = get_user_interactions(user_id)
        
        assert result == []
    
    def test_get_user_interactions_with_empty_user_id_raises_error(self):
        """Getting interactions with empty user_id should raise ValidationError"""
        with pytest.raises(ValidationError) as exc_info:
            get_user_interactions('')
        
        assert exc_info.value.field == 'user_id'
    
    def test_get_user_interactions_with_invalid_type_raises_error(self):
        """Getting interactions with invalid type should raise ValidationError"""
        with pytest.raises(ValidationError) as exc_info:
            get_user_interactions(str(uuid4()), interaction_type='invalid_type')
        
        assert exc_info.value.field == 'interaction_type'
    
    @patch('backend.data_access.get_interactions_table')
    def test_get_user_interactions_sorted_by_timestamp(self, mock_get_table):
        """Interactions should be sorted by timestamp descending (most recent first)"""
        user_id = str(uuid4())
        
        # Mock returns items in descending order (most recent first)
        interactions = [
            {
                'interaction_id': str(uuid4()),
                'user_id': user_id,
                'scheme_id': str(uuid4()),
                'interaction_type': 'question',
                'timestamp': '2024-01-15T12:00:00Z'  # Most recent
            },
            {
                'interaction_id': str(uuid4()),
                'user_id': user_id,
                'scheme_id': str(uuid4()),
                'interaction_type': 'view',
                'timestamp': '2024-01-15T10:00:00Z'  # Oldest
            }
        ]
        
        mock_table = Mock()
        mock_table.query = Mock(return_value={'Items': interactions})
        mock_get_table.return_value = mock_table
        
        result = get_user_interactions(user_id)
        
        # Verify ScanIndexForward=False was used (descending order)
        call_args = mock_table.query.call_args[1]
        assert call_args['ScanIndexForward'] == False
        
        # Verify most recent is first
        assert result[0]['timestamp'] > result[1]['timestamp']
