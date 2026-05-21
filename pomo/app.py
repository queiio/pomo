from datetime import datetime, timedelta

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Center, Vertical
from textual.reactive import reactive
from textual.widgets import Footer, Header, ProgressBar, Static

from .state import Phase, Session, Settings, Stats, duration_for, next_phase


def format_time(seconds: int) -> str:
    seconds = max(0, seconds)
    minutes, secs = divmod(seconds, 60)
    return f"{minutes:02d}:{secs:02d}"


class PomoApp(App[None]):
    CSS = """
    Screen { align: center middle; }

    #card {
        width: 60;
        height: auto;
        border: round $accent;
        padding: 1 2;
    }

    #phase {
        text-align: center;
        text-style: bold;
        color: $accent;
        padding-bottom: 1;
    }

    #timer {
        text-align: center;
        text-style: bold;
        padding-bottom: 1;
    }

    #bar { margin: 0 0 1 0; }

    #stats {
        color: $text-muted;
        text-align: center;
        padding-top: 1;
    }
    """

    BINDINGS = [
        Binding("space", "toggle", "play/pause"),
        Binding("s", "skip", "skip phase"),
        Binding("r", "reset", "reset session"),
        Binding("q", "quit", "quit"),
    ]

    phase: reactive[Phase] = reactive(Phase.FOCUS)
    remaining: reactive[int] = reactive(0)
    running: reactive[bool] = reactive(False)

    def __init__(self, settings: Settings | None = None) -> None:
        super().__init__()
        self.settings = settings or Settings()
        self.stats = Stats()
        self._timer = None
        self._current_started: datetime | None = None
        self._current_duration: int = 0

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Center():
            with Vertical(id="card"):
                yield Static("press space to start", id="phase")
                yield Static("00:00", id="timer")
                yield ProgressBar(
                    total=100,
                    show_eta=False,
                    show_percentage=False,
                    id="bar",
                )
                yield Static("", id="stats")
        yield Footer()

    def on_mount(self) -> None:
        self._timer = self.set_interval(1.0, self._tick, pause=True)
        self._enter_phase(Phase.FOCUS, autostart=False)
        self._refresh()

    def _enter_phase(self, phase: Phase, autostart: bool) -> None:
        self.phase = phase
        self._current_duration = duration_for(phase, self.settings)
        self.remaining = self._current_duration
        self._current_started = datetime.now() if autostart else None
        self.running = autostart
        if self._timer is not None:
            if autostart:
                self._timer.resume()
            else:
                self._timer.pause()

    def _tick(self) -> None:
        if not self.running or self.remaining <= 0:
            return
        self.remaining -= 1
        if self.remaining == 0:
            self._complete_phase()

    def _complete_phase(self) -> None:
        if self._current_started is not None:
            elapsed = int((datetime.now() - self._current_started).total_seconds())
            self.stats.record(
                Session(
                    phase=self.phase,
                    started_at=self._current_started,
                    duration_seconds=min(elapsed, self._current_duration),
                )
            )
        self.bell()
        upcoming = next_phase(self.phase, self.stats.completed_focus, self.settings)
        self._enter_phase(upcoming, autostart=False)
        self._refresh()

    def action_toggle(self) -> None:
        if self.remaining == 0:
            self._enter_phase(Phase.FOCUS, autostart=True)
            self._refresh()
            return
        self.running = not self.running
        if self.running:
            if self._current_started is None:
                self._current_started = datetime.now()
            if self._timer is not None:
                self._timer.resume()
        elif self._timer is not None:
            self._timer.pause()
        self._refresh()

    def action_skip(self) -> None:
        upcoming = next_phase(self.phase, self.stats.completed_focus, self.settings)
        self._enter_phase(upcoming, autostart=False)
        self._refresh()

    def action_reset(self) -> None:
        self.stats = Stats()
        self._enter_phase(Phase.FOCUS, autostart=False)
        self._refresh()

    def watch_remaining(self, _: int) -> None:
        self._refresh()

    def watch_running(self, _: bool) -> None:
        self._refresh()

    def watch_phase(self, _: Phase) -> None:
        self._refresh()

    def _refresh(self) -> None:
        label = self.phase.value
        if not self.running:
            if self.remaining == self._current_duration:
                label += " — press space to start"
            else:
                label += " — paused"
        self.query_one("#phase", Static).update(label)
        self.query_one("#timer", Static).update(format_time(self.remaining))
        bar = self.query_one("#bar", ProgressBar)
        bar.update(
            total=max(1, self._current_duration),
            progress=self._current_duration - self.remaining,
        )
        focus = self.stats.completed_focus
        total = str(timedelta(seconds=self.stats.total_focus_seconds))
        self.query_one("#stats", Static).update(
            f"focus sessions: {focus}   ·   total focus time: {total}"
        )


def main() -> None:
    PomoApp().run()


if __name__ == "__main__":
    main()
