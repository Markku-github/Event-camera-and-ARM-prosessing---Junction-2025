"""
RPM Analyzer - Main class for rotation speed detection.
"""

import numpy as np
from .signal_utils import SignalProcessor


class RPMAnalyzer:
    """
    Analyzes rotation speed from event camera polarity counts.
    
    Works for fans, drone propellers, and other rotating objects.
    """
    
    def __init__(self, num_blades=4, window_size=100, update_interval=30):
        """
        Initialize RPM analyzer.
        
        Args:
            num_blades: Number of blades/wings (4 for typical fan)
            window_size: Number of samples to keep in history
            update_interval: Calculate RPM every N updates (for performance)
        """
        self.num_blades = num_blades
        self.window_size = window_size
        self.update_interval = update_interval
        
        # History buffers
        self.polarity_history = []
        self.timestamp_history = []
        
        # Current state
        self.current_rpm = None
        self.rpm_confidence = 0.0
        self.update_counter = 0
        
        # Signal processor
        self.signal_processor = SignalProcessor()
    
    def update(self, polarity_count, timestamp):
        """
        Add new measurement to history.
        
        Args:
            polarity_count: Total events (positive + negative) in batch
            timestamp: Time in seconds
        """
        print(f"[ANALYZER] update() called: polarity={polarity_count:.1f}, timestamp={timestamp/1e6:.3f}s, history_len={len(self.polarity_history)}")
        
        self.polarity_history.append(polarity_count)
        self.timestamp_history.append(timestamp)
        
        # Keep only recent history
        if len(self.polarity_history) > self.window_size:
            self.polarity_history.pop(0)
            self.timestamp_history.pop(0)
        
        self.update_counter += 1
        
        # Calculate RPM periodically (not every frame for performance)
        if self.update_counter >= self.update_interval:
            self._calculate_rpm()
            self.update_counter = 0
    
    def _calculate_rpm(self):
        """
        Calculate current RPM from history.
        Internal method called by update().
        """
        if len(self.polarity_history) < 30:
            # Not enough data yet
            self.current_rpm = None
            self.rpm_confidence = 0.0
            return
        
        # Convert to numpy arrays
        signal = np.array(self.polarity_history)
        timestamps = np.array(self.timestamp_history)
        
        # DEBUG: Print signal info
        print(f"[RPM DEBUG] Samples: {len(signal)}, Range: {signal.min():.1f}-{signal.max():.1f}, Mean: {signal.mean():.1f}, Std: {signal.std():.1f}")
        
        # Optional: smooth signal to reduce noise
        signal_smoothed = self.signal_processor.smooth_signal(signal, window_size=3)
        
        # Find peaks with lower threshold for event camera data
        peaks, properties = self.signal_processor.find_peaks(
            signal_smoothed,
            prominence=2,  # Lower threshold for small event counts
            distance=3     # Min 3 samples between peaks (faster response)
        )
        
        print(f"[RPM DEBUG] Peaks found: {len(peaks)}")
        
        if len(peaks) < 2:
            # Not enough peaks found
            self.current_rpm = None
            self.rpm_confidence = 0.0
            return
        
        # Calculate frequency from peaks
        frequency_hz, frequency_std = self.signal_processor.calculate_frequency(
            peaks, timestamps
        )
        
        std_str = f"{frequency_std:.2f}" if frequency_std is not None else "N/A"
        print(f"[RPM DEBUG] Frequency: {frequency_hz:.2f} Hz (std: {std_str})")
        
        if frequency_hz is None or frequency_hz <= 0:
            self.current_rpm = None
            self.rpm_confidence = 0.0
            return
        
        # Convert frequency to RPM
        # frequency_hz = blades passing per second
        # RPM = (frequency_hz / num_blades) * 60
        rpm = (frequency_hz * 60) / self.num_blades
        
        print(f"[RPM DEBUG] Calculated RPM: {rpm:.0f} (blades: {self.num_blades})")
        
        # Calculate confidence based on consistency of peak intervals
        if frequency_std is not None and frequency_hz > 0:
            # Coefficient of variation (lower is better)
            cv = frequency_std / frequency_hz
            # Convert to confidence (0-1, higher is better)
            confidence = max(0.0, min(1.0, 1.0 - cv))
        else:
            confidence = 0.5  # Medium confidence
        
        # Only accept reasonable RPM values
        if 100 <= rpm <= 10000:  # Reasonable range for fans/drones
            self.current_rpm = rpm
            self.rpm_confidence = confidence
            print(f"[RPM DEBUG] ✓ RPM accepted: {rpm:.0f} (confidence: {confidence:.2f})")
        else:
            self.current_rpm = None
            self.rpm_confidence = 0.0
            print(f"[RPM DEBUG] ✗ RPM rejected: {rpm:.0f} (out of range 100-10000)")
    
    def get_rpm(self):
        """
        Get current RPM estimate.
        
        Returns:
            dict with 'rpm', 'confidence', or None if not enough data
        """
        if self.current_rpm is None:
            return None
        
        return {
            'rpm': self.current_rpm,
            'confidence': self.rpm_confidence,
            'num_blades': self.num_blades,
            'samples': len(self.polarity_history)
        }
    
    def reset(self):
        """Clear all history and reset analyzer."""
        self.polarity_history.clear()
        self.timestamp_history.clear()
        self.current_rpm = None
        self.rpm_confidence = 0.0
        self.update_counter = 0
