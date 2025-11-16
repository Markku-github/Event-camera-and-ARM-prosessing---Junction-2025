"""
Signal processing utilities for RPM detection.
Peak detection and frequency analysis.
"""

import numpy as np


class SignalProcessor:
    """Signal processing tools for RPM analysis."""
    
    @staticmethod
    def find_peaks(signal, prominence=None, distance=None, height=None):
        """
        Find peaks in signal using scipy.signal.find_peaks.
        
        Args:
            signal: 1D array of values
            prominence: Minimum peak prominence (auto-detect if None)
            distance: Minimum distance between peaks
            height: Minimum peak height
            
        Returns:
            Array of peak indices
        """
        try:
            from scipy.signal import find_peaks as scipy_find_peaks
            
            # Auto-detect prominence if not provided
            if prominence is None:
                signal_std = np.std(signal)
                prominence = max(signal_std * 0.5, 2.0)  # At least 2 or 0.5*std
            
            # Auto-detect distance if not provided
            if distance is None:
                distance = max(len(signal) // 50, 3)  # At least 3 samples
            
            peaks, properties = scipy_find_peaks(
                signal,
                prominence=prominence,
                distance=distance,
                height=height
            )
            
            return peaks, properties
            
        except ImportError:
            # Fallback: simple peak detection without scipy
            return SignalProcessor._simple_peak_detection(signal, prominence, distance)
    
    @staticmethod
    def _simple_peak_detection(signal, threshold, min_distance):
        """
        Simple peak detection fallback (no scipy required).
        Finds local maxima above threshold.
        """
        signal = np.array(signal)
        peaks = []
        
        for i in range(1, len(signal) - 1):
            # Check if local maximum
            if signal[i] > signal[i-1] and signal[i] > signal[i+1]:
                # Check threshold
                if threshold is None or signal[i] > threshold:
                    # Check distance from previous peak
                    if not peaks or (i - peaks[-1]) >= min_distance:
                        peaks.append(i)
        
        return np.array(peaks), {}
    
    @staticmethod
    def calculate_frequency(peaks, timestamps):
        """
        Calculate frequency from peak timestamps.
        
        Args:
            peaks: Indices of peaks
            timestamps: Time values for each sample
            
        Returns:
            frequency_hz, std_dev
        """
        if len(peaks) < 2:
            return None, None
        
        # Get timestamps of peaks
        peak_times = np.array([timestamps[i] for i in peaks])
        
        # Calculate time differences between consecutive peaks
        time_diffs = np.diff(peak_times)
        
        if len(time_diffs) == 0:
            return None, None
        
        # Calculate frequency from average period
        avg_period = np.mean(time_diffs)
        std_period = np.std(time_diffs)
        
        if avg_period <= 0:
            return None, None
        
        frequency_hz = 1.0 / avg_period
        frequency_std = (std_period / avg_period) * frequency_hz if avg_period > 0 else 0
        
        return frequency_hz, frequency_std
    
    @staticmethod
    def smooth_signal(signal, window_size=5):
        """
        Simple moving average smoothing.
        
        Args:
            signal: 1D array
            window_size: Smoothing window size
            
        Returns:
            Smoothed signal
        """
        if window_size <= 1:
            return signal
        
        signal = np.array(signal)
        kernel = np.ones(window_size) / window_size
        
        # Use 'valid' mode to avoid edge effects
        smoothed = np.convolve(signal, kernel, mode='same')
        
        return smoothed
