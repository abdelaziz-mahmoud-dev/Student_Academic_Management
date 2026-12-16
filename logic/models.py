"""Logic tier - domain classes. Each validates itself and raises ValidationError."""
import re
from dataclasses import dataclass
from typing import Optional

from .constants import DAYS, SLOTS
from .exceptions import ValidationError


@dataclass
class Student:
    name: str
    year: int
    department_id: int
    email: str
    id: Optional[int] = None

    def __post_init__(self):
        self.name = (self.name or "").strip()
        self.email = (self.email or "").strip().lower()
        if len(self.name) < 3:
            raise ValidationError("Student name must be at least 3 characters")
        try:
            self.year = int(self.year)
        except (TypeError, ValueError):
            raise ValidationError("Year must be a number")
        if not 1 <= self.year <= 4:
            raise ValidationError("Year must be between 1 and 4")
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", self.email):
            raise ValidationError("Enter a valid email address")
        if not self.department_id:
            raise ValidationError("Choose a department")


@dataclass
class Course:
    code: str
    title: str
    credits: int
    capacity: int
    department_id: int
    day: str
    slot: str
    prereq_code: Optional[str] = None

    def __post_init__(self):
        self.code = (self.code or "").strip().upper()
        self.title = (self.title or "").strip()
        if not re.fullmatch(r"[A-Z]{2,4}\d{3}", self.code):
            raise ValidationError("Course code looks like CS101")
        if len(self.title) < 3:
            raise ValidationError("Course title is required")
        try:
            self.credits, self.capacity = int(self.credits), int(self.capacity)
        except (TypeError, ValueError):
            raise ValidationError("Credits and capacity must be numbers")
        if not 1 <= self.credits <= 6:
            raise ValidationError("Credits must be between 1 and 6")
        if self.capacity < 1:
            raise ValidationError("Capacity must be at least 1")
        if self.day not in DAYS or self.slot not in SLOTS:
            raise ValidationError("Choose a valid day and time slot")
        if not self.prereq_code or self.prereq_code == "None":
            self.prereq_code = None
        elif self.prereq_code == self.code:
            raise ValidationError("A course cannot be its own prerequisite")


@dataclass
class Enrollment:
    student_id: int
    course_code: str
    semester: str
    mark: Optional[float] = None
    grade: Optional[str] = None
