"""
RPM Analyzer for Event Camera Data

Analyzes rotation speed from event camera data for:
- Fans (3-5 blades)
- Drone propellers (2-4 blades)
- Any rotating object
"""

from .analyzer import RPMAnalyzer
from .signal_utils import SignalProcessor

__all__ = ['RPMAnalyzer', 'SignalProcessor']
