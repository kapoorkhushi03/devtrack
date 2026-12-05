"""Automated tests for the DevTrack reporter and issue APIs."""
import json
import tempfile
from pathlib import Path

from django.test import Client, TestCase, override_settings

from .models import CriticalIssue, Issue, LowPriorityIssue, Reporter


class DevTrackAPITests(TestCase):
    """Exercise the API using isolated temporary JSON data files."""

    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.settings_override = override_settings(
            BASE_DIR=Path(self.temp_directory.name)
        )
        self.settings_override.enable()
        self.client = Client()

    def tearDown(self):
        self.settings_override.disable()
        self.temp_directory.cleanup()

    def post_json(self, url, data):
        return self.client.post(
            url,
            data=json.dumps(data),
            content_type="application/json",
        )

    def create_reporter(self, **overrides):
        data = {
            "id": 1,
            "name": "Ada Lovelace",
            "email": "ada@example.com",
            "team": "backend",
        }
        data.update(overrides)
        return self.post_json("/api/reporters/", data)

    def create_issue(self, **overrides):
        data = {
            "id": 1,
            "title": "Login button not working on mobile",
            "description": "Users on iOS 17 cannot tap the login button",
            "status": "open",
            "priority": "critical",
            "reporter_id": 1,
        }
        data.update(overrides)
        return self.post_json("/api/issues/", data)

    def test_reporter_model_validates(self):
        reporter = Reporter(1, "Ada Lovelace", "ada@example.com", "backend")
        reporter.validate()
        self.assertEqual(
            reporter.to_dict(),
            {
                "id": 1,
                "name": "Ada Lovelace",
                "email": "ada@example.com",
                "team": "backend",
            },
        )

        with self.assertRaisesRegex(ValueError, "Name cannot be empty"):
            Reporter(1, "", "ada@example.com", "backend").validate()

        with self.assertRaisesRegex(ValueError, "Invalid email"):
            Reporter(1, "Ada", "invalid-email", "backend").validate()

    def test_issue_subclasses_override_describe(self):
        values = {
            "id": 1,
            "title": "Example issue",
            "description": "Example description",
            "status": "open",
            "reporter_id": 1,
        }
        self.assertEqual(
            CriticalIssue(priority="critical", **values).describe(),
            "[URGENT] Example issue \u2014 needs immediate attention",
        )
        self.assertEqual(
            LowPriorityIssue(priority="low", **values).describe(),
            "Example issue \u2014 low priority, handle when free",
        )
        self.assertEqual(
            Issue(priority="medium", **values).describe(),
            "Example issue [medium]",
        )

    def test_create_and_get_reporters(self):
        response = self.create_reporter()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.json(),
            {
                "id": 1,
                "name": "Ada Lovelace",
                "email": "ada@example.com",
                "team": "backend",
            },
        )

        response = self.client.get("/api/reporters/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)

        response = self.client.get("/api/reporters/?id=1")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["email"], "ada@example.com")

    def test_reporter_validation_and_not_found(self):
        response = self.create_reporter(email="not-an-email")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {"error": "Invalid email"})

        response = self.client.get("/api/reporters/?id=999")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"error": "Reporter not found"})

    def test_create_critical_issue_matches_assignment_example(self):
        response = self.create_issue()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.json(),
            {
                "id": 1,
                "title": "Login button not working on mobile",
                "description": "Users on iOS 17 cannot tap the login button",
                "status": "open",
                "priority": "critical",
                "reporter_id": 1,
                "message": (
                    "[URGENT] Login button not working on mobile "
                    "\u2014 needs immediate attention"
                ),
            },
        )

    def test_low_medium_and_high_issue_messages(self):
        expected_messages = {
            "low": "Login button not working on mobile \u2014 low priority, handle when free",
            "medium": "Login button not working on mobile [medium]",
            "high": "Login button not working on mobile [high]",
        }

        for issue_id, (priority, expected_message) in enumerate(
            expected_messages.items(), start=1
        ):
            with self.subTest(priority=priority):
                response = self.create_issue(id=issue_id, priority=priority)
                self.assertEqual(response.status_code, 201)
                self.assertEqual(response.json()["message"], expected_message)

    def test_issue_validation_failures(self):
        response = self.create_issue(title="")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {"error": "Title cannot be empty"})

        response = self.create_issue(status="unknown")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {"error": "Invalid status"})

        response = self.create_issue(priority="urgent")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {"error": "Invalid priority"})

    def test_get_all_get_by_id_and_filter_by_status(self):
        self.create_issue(id=1, status="open")
        self.create_issue(
            id=2,
            title="Resolved issue",
            description="This issue has been resolved",
            status="resolved",
            priority="high",
        )

        response = self.client.get("/api/issues/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 2)

        response = self.client.get("/api/issues/?id=2")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["title"], "Resolved issue")

        response = self.client.get("/api/issues/?status=open")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)
        self.assertEqual(response.json()[0]["id"], 1)

    def test_issue_not_found(self):
        response = self.client.get("/api/issues/?id=999")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"error": "Issue not found"})

    def test_duplicate_and_invalid_ids_are_rejected(self):
        self.create_reporter()
        response = self.create_reporter()
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json(), {"error": "Reporter with this id already exists"}
        )

        self.create_issue()
        response = self.create_issue()
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json(), {"error": "Issue with this id already exists"}
        )

        response = self.client.get("/api/issues/?id=not-a-number")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {"error": "Invalid id"})

    def test_malformed_json_returns_400(self):
        response = self.client.post(
            "/api/issues/",
            data="{bad json",
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {"error": "Invalid JSON"})
