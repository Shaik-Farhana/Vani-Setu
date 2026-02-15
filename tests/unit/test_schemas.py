"""
Unit tests for DynamoDB schema definitions and helper functions.

Requirements: 2.1, 2.2
"""

import pytest
from datetime import datetime, timedelta
from backend.schemas import (
    create_summary_id,
    parse_summary_id,
    calculate_ttl,
    ValidationConstants,
    SchemeSchema,
    UserSchema,
    SchemeSummarySchema,
    InteractionSchema
)


class TestSummaryIdHelpers:
    """Test helper functions for SchemeSummaries composite key"""
    
    def test_create_summary_id(self):
        """Test creating composite key from scheme_id and language"""
        scheme_id = "550e8400-e29b-41d4-a716-446655440000"
        language = "te"
        
        result = create_summary_id(scheme_id, language)
        
        assert result == "550e8400-e29b-41d4-a716-446655440000#te"
    
    def test_parse_summary_id_valid(self):
        """Test parsing valid composite key"""
        summary_id = "550e8400-e29b-41d4-a716-446655440000#hi"
        
        scheme_id, language = parse_summary_id(summary_id)
        
        assert scheme_id == "550e8400-e29b-41d4-a716-446655440000"
        assert language == "hi"
    
    def test_parse_summary_id_invalid(self):
        """Test parsing invalid composite key raises error"""
        invalid_id = "invalid-format"
        
        with pytest.raises(ValueError, match="Invalid summary_id format"):
            parse_summary_id(invalid_id)
    
    def test_create_and_parse_roundtrip(self):
        """Test creating and parsing summary_id is reversible"""
        scheme_id = "660e8400-e29b-41d4-a716-446655440001"
        language = "en"
        
        summary_id = create_summary_id(scheme_id, language)
        parsed_scheme_id, parsed_language = parse_summary_id(summary_id)
        
        assert parsed_scheme_id == scheme_id
        assert parsed_language == language


class TestTTLCalculation:
    """Test TTL calculation for cache expiration"""
    
    def test_calculate_ttl_default(self):
        """Test TTL calculation with default 30 days"""
        from datetime import timezone
        before = int((datetime.now(timezone.utc) + timedelta(days=30)).timestamp())
        result = calculate_ttl()
        after = int((datetime.now(timezone.utc) + timedelta(days=30)).timestamp())
        
        # Allow 1 second tolerance for test execution time
        assert before <= result <= after + 1
    
    def test_calculate_ttl_custom_days(self):
        """Test TTL calculation with custom days"""
        from datetime import timezone
        days = 7
        before = int((datetime.now(timezone.utc) + timedelta(days=days)).timestamp())
        result = calculate_ttl(days=days)
        after = int((datetime.now(timezone.utc) + timedelta(days=days)).timestamp())
        
        assert before <= result <= after + 1
    
    def test_calculate_ttl_returns_integer(self):
        """Test TTL returns integer timestamp"""
        result = calculate_ttl()
        
        assert isinstance(result, int)


class TestValidationConstants:
    """Test validation constants are correctly defined"""
    
    def test_age_constraints(self):
        """Test age validation constants"""
        assert ValidationConstants.MIN_AGE == 0
        assert ValidationConstants.MAX_AGE == 120
    
    def test_valid_genders(self):
        """Test valid gender values"""
        assert "Male" in ValidationConstants.VALID_GENDERS
        assert "Female" in ValidationConstants.VALID_GENDERS
        assert "Other" in ValidationConstants.VALID_GENDERS
        assert len(ValidationConstants.VALID_GENDERS) == 3
    
    def test_valid_education_levels(self):
        """Test valid education level values"""
        expected = ["None", "Primary", "Secondary", "Graduate", "Postgraduate"]
        assert ValidationConstants.VALID_EDUCATION_LEVELS == expected
    
    def test_valid_languages(self):
        """Test valid language codes"""
        assert "te" in ValidationConstants.VALID_LANGUAGES
        assert "hi" in ValidationConstants.VALID_LANGUAGES
        assert "en" in ValidationConstants.VALID_LANGUAGES
        assert len(ValidationConstants.VALID_LANGUAGES) == 3
    
    def test_valid_interaction_types(self):
        """Test valid interaction types"""
        assert "view" in ValidationConstants.VALID_INTERACTION_TYPES
        assert "question" in ValidationConstants.VALID_INTERACTION_TYPES
        assert "voice_input" in ValidationConstants.VALID_INTERACTION_TYPES
        assert len(ValidationConstants.VALID_INTERACTION_TYPES) == 3
    
    def test_valid_scheme_genders(self):
        """Test valid scheme gender criteria"""
        assert "Male" in ValidationConstants.VALID_SCHEME_GENDERS
        assert "Female" in ValidationConstants.VALID_SCHEME_GENDERS
        assert "All" in ValidationConstants.VALID_SCHEME_GENDERS
        assert len(ValidationConstants.VALID_SCHEME_GENDERS) == 3


class TestSchemaStructures:
    """Test schema TypedDict structures are importable and usable"""
    
    def test_scheme_schema_structure(self):
        """Test SchemeSchema can be used for type hints"""
        # This test verifies the schema is properly defined
        # TypedDict doesn't enforce at runtime, but we can check annotations
        assert hasattr(SchemeSchema, '__annotations__')
        assert 'scheme_id' in SchemeSchema.__annotations__
        assert 'name' in SchemeSchema.__annotations__
        assert 'deadline' in SchemeSchema.__annotations__
        assert 'eligibility_criteria' in SchemeSchema.__annotations__
    
    def test_user_schema_structure(self):
        """Test UserSchema can be used for type hints"""
        assert hasattr(UserSchema, '__annotations__')
        assert 'user_id' in UserSchema.__annotations__
        assert 'age' in UserSchema.__annotations__
        assert 'location' in UserSchema.__annotations__
        assert 'preferred_language' in UserSchema.__annotations__
    
    def test_scheme_summary_schema_structure(self):
        """Test SchemeSummarySchema can be used for type hints"""
        assert hasattr(SchemeSummarySchema, '__annotations__')
        assert 'summary_id' in SchemeSummarySchema.__annotations__
        assert 'scheme_id' in SchemeSummarySchema.__annotations__
        assert 'language' in SchemeSummarySchema.__annotations__
        assert 'ttl' in SchemeSummarySchema.__annotations__
    
    def test_interaction_schema_structure(self):
        """Test InteractionSchema can be used for type hints"""
        assert hasattr(InteractionSchema, '__annotations__')
        assert 'interaction_id' in InteractionSchema.__annotations__
        assert 'user_id' in InteractionSchema.__annotations__
        assert 'interaction_type' in InteractionSchema.__annotations__


class TestCompositeKeyFormat:
    """Test composite key format for SchemeSummaries table"""
    
    def test_composite_key_format_with_all_languages(self):
        """Test composite key works with all supported languages"""
        scheme_id = "test-scheme-id"
        
        for language in ValidationConstants.VALID_LANGUAGES:
            summary_id = create_summary_id(scheme_id, language)
            parsed_scheme, parsed_lang = parse_summary_id(summary_id)
            
            assert parsed_scheme == scheme_id
            assert parsed_lang == language
    
    def test_composite_key_delimiter(self):
        """Test composite key uses # as delimiter"""
        scheme_id = "abc-123"
        language = "te"
        
        result = create_summary_id(scheme_id, language)
        
        assert "#" in result
        assert result.count("#") == 1
