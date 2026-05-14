"""Shared pytest fixtures for testing the FastAPI application."""

import pytest
from fastapi.testclient import TestClient
from src.app import app, activities


@pytest.fixture
def client():
    """Provide a TestClient instance for the FastAPI app."""
    return TestClient(app)


@pytest.fixture
def reset_activities():
    """Reset activities to a known state before each test.
    
    This fixture ensures that each test starts with the original activity data,
    preventing test interdependence and allowing reliable state verification.
    """
    # Store the original state
    original_activities = {
        activity_name: {
            "description": activity["description"],
            "schedule": activity["schedule"],
            "max_participants": activity["max_participants"],
            "participants": activity["participants"].copy()
        }
        for activity_name, activity in activities.items()
    }
    
    yield
    
    # Restore the original state after the test
    activities.clear()
    for activity_name, activity_data in original_activities.items():
        activities[activity_name] = activity_data
