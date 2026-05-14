"""Integration tests for FastAPI endpoints using the AAA (Arrange-Act-Assert) pattern."""

import pytest
from fastapi.testclient import TestClient


class TestRootEndpoint:
    """Tests for GET / endpoint."""

    def test_root_redirects_to_static_index(self, client: TestClient, reset_activities):
        """
        Test that GET / redirects to /static/index.html
        
        Arrange: TestClient is ready
        Act: Make GET request to /
        Assert: Response is a redirect to /static/index.html
        """
        # Act
        response = client.get("/", follow_redirects=False)
        
        # Assert
        assert response.status_code == 307
        assert response.headers["location"] == "/static/index.html"


class TestGetActivitiesEndpoint:
    """Tests for GET /activities endpoint."""

    def test_get_activities_returns_all_activities(self, client: TestClient, reset_activities):
        """
        Test that GET /activities returns all available activities
        
        Arrange: TestClient is ready
        Act: Make GET request to /activities
        Assert: Response contains all 9 activities with correct structure
        """
        # Act
        response = client.get("/activities")
        
        # Assert
        assert response.status_code == 200
        activities_data = response.json()
        
        # Verify all 9 activities are present
        expected_activities = [
            "Chess Club",
            "Programming Class",
            "Gym Class",
            "Basketball Team",
            "Tennis Club",
            "Drama Club",
            "Art Studio",
            "Debate Team",
            "Science Club"
        ]
        assert set(activities_data.keys()) == set(expected_activities)

    def test_get_activities_has_correct_structure(self, client: TestClient, reset_activities):
        """
        Test that each activity has the required fields
        
        Arrange: TestClient is ready
        Act: Make GET request to /activities
        Assert: Each activity has description, schedule, max_participants, and participants
        """
        # Act
        response = client.get("/activities")
        activities_data = response.json()
        
        # Assert
        for activity_name, activity_info in activities_data.items():
            assert "description" in activity_info
            assert "schedule" in activity_info
            assert "max_participants" in activity_info
            assert "participants" in activity_info
            assert isinstance(activity_info["participants"], list)

    def test_get_activities_includes_existing_participants(self, client: TestClient, reset_activities):
        """
        Test that activities include their current participants
        
        Arrange: TestClient is ready
        Act: Make GET request to /activities
        Assert: Chess Club has its pre-existing participants
        """
        # Act
        response = client.get("/activities")
        activities_data = response.json()
        
        # Assert
        chess_club = activities_data["Chess Club"]
        assert "michael@mergington.edu" in chess_club["participants"]
        assert "daniel@mergington.edu" in chess_club["participants"]


class TestSignupEndpoint:
    """Tests for POST /activities/{activity_name}/signup endpoint."""

    def test_signup_success(self, client: TestClient, reset_activities):
        """
        Test successful signup for an activity
        
        Arrange: TestClient is ready, prepare email and activity name
        Act: Make POST request to signup endpoint
        Assert: Response is successful and participant is added to activity
        """
        # Arrange
        activity_name = "Chess Club"
        email = "newstudent@mergington.edu"
        
        # Act
        response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )
        
        # Assert
        assert response.status_code == 200
        assert response.json()["message"] == f"Signed up {email} for {activity_name}"
        
        # Verify participant was added
        activities_response = client.get("/activities")
        participants = activities_response.json()[activity_name]["participants"]
        assert email in participants

    def test_signup_to_multiple_different_activities(self, client: TestClient, reset_activities):
        """
        Test that a student can signup to multiple different activities
        
        Arrange: TestClient is ready, prepare email for multiple activities
        Act: Make POST requests to multiple activities
        Assert: Student is signed up to all activities
        """
        # Arrange
        email = "versatile@mergington.edu"
        activities_to_join = ["Chess Club", "Programming Class", "Drama Club"]
        
        # Act
        for activity in activities_to_join:
            response = client.post(
                f"/activities/{activity}/signup",
                params={"email": email}
            )
            assert response.status_code == 200
        
        # Assert
        activities_response = client.get("/activities")
        activities_data = activities_response.json()
        
        for activity in activities_to_join:
            assert email in activities_data[activity]["participants"]

    def test_signup_duplicate_email_error(self, client: TestClient, reset_activities):
        """
        Test that a student cannot signup twice for the same activity
        
        Arrange: TestClient is ready, email already in activity
        Act: Try to signup with an email already registered
        Assert: Response is 400 error with appropriate message
        """
        # Arrange
        activity_name = "Chess Club"
        email = "michael@mergington.edu"  # Already signed up in fixture
        
        # Act
        response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )
        
        # Assert
        assert response.status_code == 400
        assert "already signed up" in response.json()["detail"]

    def test_signup_invalid_activity_error(self, client: TestClient, reset_activities):
        """
        Test that signup fails for a non-existent activity
        
        Arrange: TestClient is ready, prepare non-existent activity name
        Act: Try to signup for non-existent activity
        Assert: Response is 404 error
        """
        # Arrange
        activity_name = "Non-Existent Activity"
        email = "student@mergington.edu"
        
        # Act
        response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )
        
        # Assert
        assert response.status_code == 404
        assert "Activity not found" in response.json()["detail"]


class TestUnregisterEndpoint:
    """Tests for DELETE /activities/{activity_name}/signup endpoint."""

    def test_unregister_success(self, client: TestClient, reset_activities):
        """
        Test successful unregistration from an activity
        
        Arrange: TestClient is ready, student is already signed up
        Act: Make DELETE request to unregister
        Assert: Response is successful and participant is removed
        """
        # Arrange
        activity_name = "Chess Club"
        email = "michael@mergington.edu"
        
        # Verify participant is signed up
        activities_response = client.get("/activities")
        assert email in activities_response.json()[activity_name]["participants"]
        
        # Act
        response = client.delete(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )
        
        # Assert
        assert response.status_code == 200
        assert response.json()["message"] == f"Unregistered {email} from {activity_name}"
        
        # Verify participant was removed
        activities_response = client.get("/activities")
        participants = activities_response.json()[activity_name]["participants"]
        assert email not in participants

    def test_unregister_multiple_participants(self, client: TestClient, reset_activities):
        """
        Test that multiple participants can unregister independently
        
        Arrange: TestClient is ready
        Act: Unregister multiple participants from same activity
        Assert: Each is removed and others remain
        """
        # Arrange
        activity_name = "Chess Club"
        email1 = "michael@mergington.edu"
        email2 = "daniel@mergington.edu"
        
        # Act & Assert - unregister first participant
        response = client.delete(
            f"/activities/{activity_name}/signup",
            params={"email": email1}
        )
        assert response.status_code == 200
        
        # Assert first participant is removed, second remains
        activities_response = client.get("/activities")
        participants = activities_response.json()[activity_name]["participants"]
        assert email1 not in participants
        assert email2 in participants
        
        # Act & Assert - unregister second participant
        response = client.delete(
            f"/activities/{activity_name}/signup",
            params={"email": email2}
        )
        assert response.status_code == 200
        
        # Assert both are now removed
        activities_response = client.get("/activities")
        participants = activities_response.json()[activity_name]["participants"]
        assert email1 not in participants
        assert email2 not in participants

    def test_unregister_invalid_activity_error(self, client: TestClient, reset_activities):
        """
        Test that unregister fails for a non-existent activity
        
        Arrange: TestClient is ready, prepare non-existent activity
        Act: Try to unregister from non-existent activity
        Assert: Response is 404 error
        """
        # Arrange
        activity_name = "Non-Existent Activity"
        email = "student@mergington.edu"
        
        # Act
        response = client.delete(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )
        
        # Assert
        assert response.status_code == 404
        assert "Activity not found" in response.json()["detail"]

    def test_unregister_participant_not_found_error(self, client: TestClient, reset_activities):
        """
        Test that unregister fails when participant is not in activity
        
        Arrange: TestClient is ready, email not in activity
        Act: Try to unregister someone not signed up
        Assert: Response is 404 error
        """
        # Arrange
        activity_name = "Chess Club"
        email = "not_signed_up@mergington.edu"
        
        # Act
        response = client.delete(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )
        
        # Assert
        assert response.status_code == 404
        assert "Participant not found" in response.json()["detail"]


class TestSignupAndUnregisterFlow:
    """Integration tests for signup and unregister workflows."""

    def test_signup_then_unregister_flow(self, client: TestClient, reset_activities):
        """
        Test complete flow of signing up and then unregistering
        
        Arrange: TestClient is ready
        Act: Sign up for activity, then unregister
        Assert: User is added then removed successfully
        """
        # Arrange
        activity_name = "Art Studio"
        email = "artist@mergington.edu"
        
        # Act - Sign up
        signup_response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )
        assert signup_response.status_code == 200
        
        # Assert signup successful
        activities_response = client.get("/activities")
        assert email in activities_response.json()[activity_name]["participants"]
        
        # Act - Unregister
        unregister_response = client.delete(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )
        assert unregister_response.status_code == 200
        
        # Assert unregister successful
        activities_response = client.get("/activities")
        assert email not in activities_response.json()[activity_name]["participants"]

    def test_signup_multiple_times_same_activity_and_unregister(self, client: TestClient, reset_activities):
        """
        Test that user can signup, unregister, and signup again to the same activity
        
        Arrange: TestClient is ready
        Act: Sign up, unregister, sign up again
        Assert: Each operation is successful
        """
        # Arrange
        activity_name = "Tennis Club"
        email = "player@mergington.edu"
        
        # Act & Assert - First signup
        response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )
        assert response.status_code == 200
        
        # Act & Assert - Unregister
        response = client.delete(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )
        assert response.status_code == 200
        
        # Act & Assert - Sign up again
        response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )
        assert response.status_code == 200
        
        # Final Assert
        activities_response = client.get("/activities")
        assert email in activities_response.json()[activity_name]["participants"]
