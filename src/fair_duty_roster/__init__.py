"""Fair, continuous duty-roster generation."""

from .roster import Assignment, RosterConfig, build_roster, load_config, summarize

__all__ = ["Assignment", "RosterConfig", "build_roster", "load_config", "summarize"]
__version__ = "0.1.0"
