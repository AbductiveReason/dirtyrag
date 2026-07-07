"""Dataclasses for state objects."""


from dataclasses import dataclass


@dataclass
class Player:
    id: str
    name: str
    created_at: str


@dataclass
class Submission:
    id: int
    player_id: str
    level: int
    flag: str
    correct: bool
    submitted_at: str


@dataclass
class Progress:
    player_id: str
    level: int
    completed: bool
    completed_at: str | None
