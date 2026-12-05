"""Object-oriented domain models used by the DevTrack API.

These classes intentionally do not use Django's ORM.  They demonstrate
abstraction, inheritance, validation, and method overriding while the views
persist their dictionaries in JSON files.
"""
from abc import ABC, abstractmethod


class BaseEntity(ABC):
    """Abstract base class shared by Reporter and Issue."""

    @abstractmethod
    def validate(self):
        """Validate the entity and raise ValueError when it is invalid."""
        pass

    def to_dict(self):
        """Return the entity's attributes as a dictionary."""
        return {
            key: value
            for key, value in self.__dict__.items()
        }


class Reporter(BaseEntity):
    """A person who files issues."""

    def __init__(self, id, name, email, team):
        self.id = id
        self.name = name
        self.email = email
        self.team = team

    def validate(self):
        if not self.name or not str(self.name).strip():
            raise ValueError("Name cannot be empty")
        if not self.email or "@" not in str(self.email):
            raise ValueError("Invalid email")
        if not self.team or not str(self.team).strip():
            raise ValueError("Team cannot be empty")


class Issue(BaseEntity):
    """A bug report or task filed by a reporter."""

    ALLOWED_STATUSES = ("open", "in_progress", "resolved", "closed")
    ALLOWED_PRIORITIES = ("low", "medium", "high", "critical")

    def __init__(self, id, title, description, status, priority, reporter_id):
        self.id = id
        self.title = title
        self.description = description
        self.status = status
        self.priority = priority
        self.reporter_id = reporter_id

    def validate(self):
        if not self.title or not str(self.title).strip():
            raise ValueError("Title cannot be empty")
        if not self.description or not str(self.description).strip():
            raise ValueError("Description cannot be empty")
        if self.status not in self.ALLOWED_STATUSES:
            raise ValueError("Invalid status")
        if self.priority not in self.ALLOWED_PRIORITIES:
            raise ValueError("Invalid priority")

    def describe(self):
        return f"{self.title} [{self.priority}]"


class CriticalIssue(Issue):
    """Issue subclass that adds urgent behavior for critical priorities."""

    def describe(self):
        return f"[URGENT] {self.title} \u2014 needs immediate attention"


class LowPriorityIssue(Issue):
    """Issue subclass that describes low-priority work."""

    def describe(self):
        return f"{self.title} \u2014 low priority, handle when free"


def build_issue(data):
    """Instantiate the correct Issue subclass for the supplied data."""
    issue_class = Issue
    if data.get("priority") == "critical":
        issue_class = CriticalIssue
    elif data.get("priority") == "low":
        issue_class = LowPriorityIssue

    return issue_class(
        id=data.get("id"),
        title=data.get("title"),
        description=data.get("description"),
        status=data.get("status"),
        priority=data.get("priority"),
        reporter_id=data.get("reporter_id"),
    )
