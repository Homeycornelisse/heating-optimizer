"""Thermal analysis: heating/cooling segments, RC model, room profiles."""

from .profile import RoomData, RoomThermalProfile, analyze_room
from .rc_model import RCFit, fit_cooling, time_to_reach
from .segments import CoolingSegment, HeatingSegment, find_cooling_segments, find_heating_segments

__all__ = [
    "CoolingSegment",
    "HeatingSegment",
    "RCFit",
    "RoomData",
    "RoomThermalProfile",
    "analyze_room",
    "find_cooling_segments",
    "find_heating_segments",
    "fit_cooling",
    "time_to_reach",
]
