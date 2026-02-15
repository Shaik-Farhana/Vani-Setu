"""
Integration tests for user data access operations

Tests end-to-end user CRUD operations with mocked DynamoDB.
"""

import pytest
from moto import mock_aws
import boto3
from datetime import datetime

import backend.data_access as data_access
from backend.config import AWS_REGION, USERS_TABLE


@pytest.fixture
def dynamodb_table():
    """Create a mocked DynamoDB table for testing"""
    with mock_aws():
        # Reset global state
        data_access._dynamodb = None
        data_access._users_table = None
        
        # Create DynamoDB resource
        dynamodb = boto3.resource('dynamodb', region_name=AWS_REGION)
        
        # Create Users table
        table = dynamodb.create_table(
            TableName=USERS_TABLE,
            KeySchema=[
                {'AttributeName': 'user_id', 'KeyType': 'HASH'}
            ],
            AttributeDefinitions=[
                {'AttributeName': 'user_id', 'AttributeType': 'S'}
            ],
            BillingMode='PAY_PER_REQUEST'
        )
        
        # Wait for table to be created
        table.meta.client.get_waiter('table_exists').wait(TableName=USERS_TABLE)
        
        yield table
        
        # Reset global state after test
        data_access._dynamodb = None
        data_access._users_table = None


@mock_aws
def test_create_and_retrieve_user_round_trip(dynamodb_table):
    """
    Test creating a user and retrieving it preserves all fields.
    Validates Property 3: Profile Storage Round-Trip
    """
    from backend.data_access import create_user, get_user
    
    # Create user
    created_user = create_user(
        age=25,
        gender='Female',
        income=300000,
        location={'state': 'Telangana', 'district': 'Hyderabad'},
        education='Graduate',
        occupation='Student',
        preferred_language='te'
    )
    
    user_id = created_user['user_id']
    
    # Retrieve user
    retrieved_user = get_user(user_id)
    
    # Verify all fields are preserved
    assert retrieved_user is not None
    assert retrieved_user['user_id'] == user_id
    assert retrieved_user['age'] == 25
    assert retrieved_user['gender'] == 'Female'
    assert retrieved_user['income'] == 300000
    assert retrieved_user['location'] == {'state': 'Telangana', 'district': 'Hyderabad'}
    assert retrieved_user['education'] == 'Graduate'
    assert retrieved_user['occupation'] == 'Student'
    assert retrieved_user['preferred_language'] == 'te'
    assert 'created_at' in retrieved_user
    assert 'updated_at' in retrieved_user


@mock_aws
def test_update_user_preserves_other_fields(dynamodb_table):
    """
    Test updating specific fields preserves other fields.
    Validates partial update functionality.
    """
    from backend.data_access import create_user, update_user
    
    # Create user
    created_user = create_user(
        age=30,
        gender='Male',
        income=500000,
        location={'state': 'Karnataka', 'district': 'Bangalore'},
        education='Postgraduate',
        occupation='Engineer',
        preferred_language='en'
    )
    
    user_id = created_user['user_id']
    original_created_at = created_user['created_at']
    
    # Update only age and income
    updated_user = update_user(user_id, age=31, income=550000)
    
    # Verify updated fields changed
    assert updated_user['age'] == 31
    assert updated_user['income'] == 550000
    
    # Verify other fields preserved
    assert updated_user['gender'] == 'Male'
    assert updated_user['location'] == {'state': 'Karnataka', 'district': 'Bangalore'}
    assert updated_user['education'] == 'Postgraduate'
    assert updated_user['occupation'] == 'Engineer'
    assert updated_user['preferred_language'] == 'en'
    
    # Verify timestamps
    assert updated_user['created_at'] == original_created_at  # Should not change
    assert updated_user['updated_at'] != original_created_at  # Should be updated


@mock_aws
def test_multiple_users_independent(dynamodb_table):
    """
    Test that multiple users can be created and retrieved independently.
    """
    from backend.data_access import create_user, get_user
    
    # Create first user
    user1 = create_user(
        age=25,
        gender='Female',
        income=300000,
        location={'state': 'Telangana', 'district': 'Hyderabad'},
        education='Graduate',
        occupation='Student',
        preferred_language='te'
    )
    
    # Create second user
    user2 = create_user(
        age=35,
        gender='Male',
        income=800000,
        location={'state': 'Maharashtra', 'district': 'Mumbai'},
        education='Postgraduate',
        occupation='Manager',
        preferred_language='hi'
    )
    
    # Verify different user_ids
    assert user1['user_id'] != user2['user_id']
    
    # Retrieve both users
    retrieved_user1 = get_user(user1['user_id'])
    retrieved_user2 = get_user(user2['user_id'])
    
    # Verify correct data for each user
    assert retrieved_user1['age'] == 25
    assert retrieved_user1['preferred_language'] == 'te'
    
    assert retrieved_user2['age'] == 35
    assert retrieved_user2['preferred_language'] == 'hi'


@mock_aws
def test_get_nonexistent_user_returns_none(dynamodb_table):
    """
    Test that retrieving a non-existent user returns None.
    """
    from backend.data_access import get_user
    
    result = get_user('nonexistent-user-id')
    assert result is None


@mock_aws
def test_update_nonexistent_user_raises_error(dynamodb_table):
    """
    Test that updating a non-existent user raises ValueError.
    """
    from backend.data_access import update_user
    
    with pytest.raises(ValueError) as exc_info:
        update_user('nonexistent-user-id', age=30)
    
    assert 'not found' in str(exc_info.value)
