from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class Phase(str, Enum):
    FOCUS = "focus"
    SHORT_BREAK = "short break"
    LONG_BREAK = "long break"


@dataclass(frozen=True)
class Settings:
    focus_minutes: int = 25
    short_break_minutes: int = 5
    long_break_minutes: int = 15
    long_break_every: int = 4


@dataclass(frozen=True)
class Session:
    phase: Phase
    started_at: datetime
    duration_seconds: int


@dataclass
class Stats:
    completed_focus: int = 0
    total_focus_seconds: int = 0
    history: list[Session] = field(default_factory=list)

    def record(self, session: Session) -> None:
        self.history.append(session)
        if session.phase is Phase.FOCUS:
            self.completed_focus += 1
            self.total_focus_seconds += session.duration_seconds


def next_phase(current: Phase, completed_focus: int, settings: Settings) -> Phase:
    if current is Phase.FOCUS:
        if completed_focus > 0 and completed_focus % settings.long_break_every == 0:
            return Phase.LONG_BREAK
        return Phase.SHORT_BREAK
    return Phase.FOCUS


def duration_for(phase: Phase, settings: Settings) -> int:
    if phase is Phase.FOCUS:
        return settings.focus_minutes * 60
    if phase is Phase.SHORT_BREAK:
        return settings.short_break_minutes * 60
    return settings.long_break_minutes * 60
