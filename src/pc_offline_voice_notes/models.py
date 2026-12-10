"""Data models for voice notes."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from uuid import uuid4


class NoteStatus(Enum):
    """Status of a voice note."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class Note:
    """Represents a voice note."""

    id: str
    title: str
    content: str
    status: NoteStatus
    created_at: datetime
    updated_at: datetime
    duration_seconds: float = 0.0
    tags: set[str] = field(default_factory=set)

    @classmethod
    def create(cls, title: str, content: str = "") -> "Note":
        """Create a new note with default values."""
        now = datetime.now()
        return cls(
            id=str(uuid4()),
            title=title,
            content=content,
            status=NoteStatus.PENDING,
            created_at=now,
            updated_at=now,
        )

    def update_content(self, content: str) -> None:
        """Update the note content and timestamp."""
        self.content = content
        self.updated_at = datetime.now()

    def update_status(self, status: NoteStatus) -> None:
        """Update the note status and timestamp."""
        self.status = status
        self.updated_at = datetime.now()

    def set_duration(self, duration: float) -> None:
        """Set the note duration in seconds."""
        if duration < 0:
            raise ValueError("Duration cannot be negative")
        self.duration_seconds = duration
        self.updated_at = datetime.now()

    def is_complete(self) -> bool:
        """Check if the note is in a completed state."""
        return self.status == NoteStatus.COMPLETED

    def __str__(self) -> str:
        return f"Note({self.id[:8]}: {self.title})"