# DevTrack API

DevTrack is a minimal Django backend for tracking engineering issues. Reporters file issues, and each issue has a status, priority, and reporter ID. Data is persisted in `issues.json` and `reporters.json` as required by the assignment.

## Features

- Reporter creation, listing, and lookup by ID.
- Issue creation, listing, lookup by ID, and filtering by status.
- Object-oriented `Reporter` and `Issue` domain classes in `issues/models.py`.
- Shared abstract `BaseEntity` with `validate()` and `to_dict()`.
- `CriticalIssue` and `LowPriorityIssue` subclasses demonstrating inheritance and method overriding.
- JSON-file persistence with no Django ORM models.
- Automated API tests and an importable Postman collection.

## Project structure

```text
devtrack/
├── manage.py
├── requirements.txt
├── README.md
├── issues.json
├── reporters.json
├── devtrack/
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── issues/
│   ├── models.py          # OOP entities and priority subclasses
│   ├── views.py           # API request/response logic
│   ├── storage.py         # JSON load/save helpers
│   ├── urls.py            # API routes
│   └── tests.py           # Automated endpoint and model tests
└── postman/
    └── DevTrack.postman_collection.json
```

## Requirements

- Python 3.10 or newer
- pip
- Postman (for manual endpoint testing and submission screenshots)

## How to run

Open a terminal in this project directory (the directory containing `manage.py`).

### 1. Create and activate a virtual environment

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

### 2. Install Django

```bash
python -m pip install -r requirements.txt
```

### 3. Initialize Django's built-in tables

```bash
python manage.py migrate
```

DevTrack's reporters and issues do **not** use the database. This step only initializes Django's built-in apps; assignment data remains in the two JSON files.

### 4. Start the server

```bash
python manage.py runserver
```

The API is available at:

```text
http://127.0.0.1:8000
```

### 5. Run automated tests

In another terminal, with the virtual environment activated:

```bash
python manage.py test
```

The tests use temporary JSON files, so they do not overwrite `issues.json` or `reporters.json`.

## API endpoints

All request bodies use `Content-Type: application/json`.

| Method | Endpoint | Purpose | Success response |
|---|---|---|---|
| POST | `/api/reporters/` | Create a reporter | `201 Created` |
| GET | `/api/reporters/` | List all reporters | `200 OK` |
| GET | `/api/reporters/?id=1` | Find one reporter by ID | `200 OK` |
| POST | `/api/issues/` | Create an issue | `201 Created` |
| GET | `/api/issues/` | List all issues | `200 OK` |
| GET | `/api/issues/?id=1` | Find one issue by ID | `200 OK` |
| GET | `/api/issues/?status=open` | List issues with a matching status | `200 OK` |

Allowed issue statuses:

```text
open, in_progress, resolved, closed
```

Allowed issue priorities:

```text
low, medium, high, critical
```

### Reporter requests

Create a reporter:

```http
POST /api/reporters/
Content-Type: application/json

{
  "id": 1,
  "name": "Ada Lovelace",
  "email": "ada@example.com",
  "team": "backend"
}
```

Successful response (`201 Created`):

```json
{
  "id": 1,
  "name": "Ada Lovelace",
  "email": "ada@example.com",
  "team": "backend"
}
```

Validation failure (`400 Bad Request`):

```json
{
  "error": "Invalid email"
}
```

Missing reporter (`404 Not Found`):

```json
{
  "error": "Reporter not found"
}
```

### Issue requests

Create a critical issue:

```http
POST /api/issues/
Content-Type: application/json

{
  "id": 1,
  "title": "Login button not working on mobile",
  "description": "Users on iOS 17 cannot tap the login button",
  "status": "open",
  "priority": "critical",
  "reporter_id": 1
}
```

Successful response (`201 Created`):

```json
{
  "id": 1,
  "title": "Login button not working on mobile",
  "description": "Users on iOS 17 cannot tap the login button",
  "status": "open",
  "priority": "critical",
  "reporter_id": 1,
  "message": "[URGENT] Login button not working on mobile — needs immediate attention"
}
```

Validation failure (`400 Bad Request`):

```json
{
  "error": "Title cannot be empty"
}
```

Missing issue (`404 Not Found`):

```json
{
  "error": "Issue not found"
}
```

### Priority subclass behavior

The POST issue view selects a class based on priority and adds `describe()` to the response:

| Priority | Class used | Example message |
|---|---|---|
| `critical` | `CriticalIssue` | `[URGENT] Login button not working on mobile — needs immediate attention` |
| `low` | `LowPriorityIssue` | `Update README — low priority, handle when free` |
| `medium` | `Issue` | `Add filtering tests [medium]` |
| `high` | `Issue` | `Fix API routing [high]` |

## OOP design

`issues/models.py` contains the object model, rather than mixing classes into the views:

- `BaseEntity` is an abstract base class. It declares abstract `validate()` and provides shared `to_dict()` serialization.
- `Reporter` and `Issue` inherit from `BaseEntity` and implement their own validation.
- `CriticalIssue` and `LowPriorityIssue` inherit from `Issue` and override `describe()`.
- `build_issue()` is a factory helper that chooses the correct class for the requested priority.

## Design decision: separate domain objects from persistence

I kept the OOP classes independent of Django's ORM and placed JSON loading/saving in `issues/storage.py`. This makes the inheritance and validation rules easy to understand and test, while the views remain responsible for HTTP concerns such as request parsing, status codes, and query parameters. The trade-off is that JSON files do not provide database features such as concurrent writes or relational constraints, which is acceptable for this small assignment but would not be ideal for a production multi-user service.

IDs are supplied by the client because the assignment's example request includes `id`. The API checks for duplicate IDs before appending a record.

## Testing in Postman

1. Start the Django server with `python manage.py runserver`.
2. In Postman, select **Import** and choose:

   ```text
   postman/DevTrack.postman_collection.json
   ```

3. The collection uses a `base_url` variable set to `http://127.0.0.1:8000`.
4. Run **Reporters → Create reporter - success** first.
5. Run **Issues → Create critical issue - success**.
6. Try the remaining GET, filtering, low/medium-priority, validation-failure, and not-found requests.
7. To repeat a creation test with the same ID, remove that record from the relevant JSON file or use a new unique ID.

### Postman screenshot evidence

Create a `docs` folder and add at least these two screenshots before submission:

- `docs/postman-success.png` — a successful request showing the `201` or `200` status and response body.
- `docs/postman-failure.png` — a validation failure or missing-record request showing the `400` or `404` status and error body.

After adding the files, include them here:

```markdown
### Successful request
![Successful Postman request](docs/postman-success.png)

### Failed request
![Failed Postman request](docs/postman-failure.png)
```

The included collection contains suitable requests for both screenshots:

- Success: **Issues → Create critical issue - success** (`201 Created`).
- Failure: **Issues → Create issue - empty title failure** (`400 Bad Request`).
- Alternative failure: **Issues → Get issue - not found** (`404 Not Found`).

## Push to GitHub

Create an empty **public** repository on GitHub, then run these commands from this project directory. Replace `YOUR_USERNAME` and `YOUR_REPOSITORY` with your values.

```bash
git init
git add .
git commit -m "Build DevTrack issue tracking API"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
git push -u origin main
```

If Git asks you to identify yourself, configure it first:

```bash
git config --global user.name "Your Name"
git config --global user.email "your-email@example.com"
```

Before pushing, make sure your Postman screenshots are saved under `docs/`, referenced in this README, and included in `git add .`.
