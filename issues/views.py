"""API views for reporters and issues.

The views use plain Python domain objects from models.py and persist their
serialized dictionaries in reporters.json and issues.json.
"""
import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .models import Reporter, build_issue
from .storage import load_records, save_records

REPORTERS_FILE = "reporters.json"
ISSUES_FILE = "issues.json"


def json_response(data, status=200):
    """Return readable JSON while preserving characters such as the em dash."""
    return JsonResponse(
        data,
        status=status,
        safe=not isinstance(data, list),
        json_dumps_params={"ensure_ascii": False},
    )


def parse_json_body(request):
    """Decode a JSON request body and require it to be an object."""
    try:
        data = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise ValueError("Invalid JSON")

    if not isinstance(data, dict):
        raise ValueError("Request body must be a JSON object")
    return data


def parse_id(raw_id):
    """Convert a query-string ID to an integer or raise a useful error."""
    try:
        return int(raw_id)
    except (TypeError, ValueError):
        raise ValueError("Invalid id")


def find_record(records, record_id):
    """Return the record with a matching integer ID, or None."""
    for record in records:
        if record.get("id") == record_id:
            return record
    return None


def has_duplicate_id(records, record_id):
    """Check the unique-ID rule before adding a record."""
    return any(record.get("id") == record_id for record in records)


@csrf_exempt
def reporters(request):
    """GET all reporters or POST a new reporter at /api/reporters/."""
    if request.method == "GET":
        return get_reporters(request)
    if request.method == "POST":
        return create_reporter(request)
    return json_response({"error": "Method not allowed"}, status=405)


def get_reporters(request):
    """List all reporters, or return one when ?id= is supplied."""
    all_reporters = load_records(REPORTERS_FILE)
    raw_id = request.GET.get("id")

    if raw_id is not None:
        try:
            reporter_id = parse_id(raw_id)
        except ValueError as error:
            return json_response({"error": str(error)}, status=400)

        reporter = find_record(all_reporters, reporter_id)
        if reporter is None:
            return json_response({"error": "Reporter not found"}, status=404)
        return json_response(reporter)

    return json_response(all_reporters)


def create_reporter(request):
    """Validate and store a new reporter."""
    try:
        data = parse_json_body(request)
        reporter = Reporter(
            id=data.get("id"),
            name=data.get("name"),
            email=data.get("email"),
            team=data.get("team"),
        )
        reporter.validate()
    except ValueError as error:
        return json_response({"error": str(error)}, status=400)

    all_reporters = load_records(REPORTERS_FILE)
    if has_duplicate_id(all_reporters, reporter.id):
        return json_response(
            {"error": "Reporter with this id already exists"}, status=400
        )

    reporter_data = reporter.to_dict()
    all_reporters.append(reporter_data)
    save_records(REPORTERS_FILE, all_reporters)
    return json_response(reporter_data, status=201)


@csrf_exempt
def issues(request):
    """GET issues or POST a new issue at /api/issues/."""
    if request.method == "GET":
        return get_issues(request)
    if request.method == "POST":
        return create_issue(request)
    return json_response({"error": "Method not allowed"}, status=405)


def get_issues(request):
    """List all issues, find one by ID, or filter by status."""
    all_issues = load_records(ISSUES_FILE)
    raw_id = request.GET.get("id")
    status_filter = request.GET.get("status")

    if raw_id is not None:
        try:
            issue_id = parse_id(raw_id)
        except ValueError as error:
            return json_response({"error": str(error)}, status=400)

        issue = find_record(all_issues, issue_id)
        if issue is None:
            return json_response({"error": "Issue not found"}, status=404)
        return json_response(issue)

    if status_filter is not None:
        filtered_issues = [
            issue
            for issue in all_issues
            if issue.get("status") == status_filter
        ]
        return json_response(filtered_issues)

    return json_response(all_issues)


def create_issue(request):
    """Create the correct Issue subclass, validate it, and store it."""
    try:
        data = parse_json_body(request)
        issue = build_issue(data)
        issue.validate()
    except ValueError as error:
        return json_response({"error": str(error)}, status=400)

    all_issues = load_records(ISSUES_FILE)
    if has_duplicate_id(all_issues, issue.id):
        return json_response(
            {"error": "Issue with this id already exists"}, status=400
        )

    issue_data = issue.to_dict()
    all_issues.append(issue_data)
    save_records(ISSUES_FILE, all_issues)

    response_data = issue.to_dict()
    response_data["message"] = issue.describe()
    return json_response(response_data, status=201)
