"""Automatic control (opt-in). Pure decision logic, no platform code."""

from .controller import ControlInput, Decision, decide

__all__ = ["ControlInput", "Decision", "decide"]
