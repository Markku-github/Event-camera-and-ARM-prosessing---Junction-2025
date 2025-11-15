"""
Event loader module for reading event camera data using evio library.
Processes events into batches for streaming to STM32.
"""
import sys
import os
import numpy as np

# Add evio to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'evio', 'src'))

from evio.source.dat_file import DatFileSource


class EventBatch:
    """Container for a batch of events."""
    def __init__(self, x_coords, y_coords, timestamps, polarities):
        self.x_coords = x_coords.astype(np.uint16)
        self.y_coords = y_coords.astype(np.uint16)
        self.timestamps = timestamps.astype(np.int64)
        self.polarities = polarities.astype(np.int8)
        self.count = len(x_coords)
    
    def to_bytes(self):
        """
        Serialize batch to bytes for UART transmission.
        Format: [count:4] [x_coords] [y_coords] [timestamps] [polarities]
        """
        count_bytes = np.uint32(self.count).tobytes()
        x_bytes = self.x_coords.tobytes()
        y_bytes = self.y_coords.tobytes()
        t_bytes = self.timestamps.tobytes()
        p_bytes = self.polarities.tobytes()
        
        return count_bytes + x_bytes + y_bytes + t_bytes + p_bytes
    
    def __repr__(self):
        return f"EventBatch(count={self.count}, time_range=[{self.timestamps[0]}-{self.timestamps[-1]}])"


class EventLoader:
    """Loads event camera data and creates batches for streaming."""
    
    def __init__(self, dat_file_path, batch_size=1000, time_window_us=10000):
        """
        Initialize event loader.
        
        Args:
            dat_file_path: Path to .dat event file
            batch_size: Maximum number of events per batch
            time_window_us: Time window for batching in microseconds
        """
        self.dat_file_path = dat_file_path
        self.batch_size = batch_size
        self.time_window_us = time_window_us
        self.source = None
        self.all_events = None
        self.current_index = 0
        
        print(f"Loading event data from: {dat_file_path}")
        self._load_data()
    
    def _load_data(self):
        """Load all event data from file."""
        # Initialize DatFileSource with window length
        self.source = DatFileSource(
            self.dat_file_path,
            width=1280,
            height=720,
            window_length_us=self.time_window_us
        )
        
        # Collect all events by iterating through ranges
        x_list = []
        y_list = []
        t_list = []
        p_list = []
        
        # Read all event ranges
        for batch_range in self.source.ranges():
            # Get event indices for this window
            event_indexes = self.source.order[batch_range.start:batch_range.stop]
            
            if len(event_indexes) > 0:
                # Decode packed event words
                words = self.source.event_words[event_indexes].astype(np.uint32, copy=False)
                
                x = (words & 0x3FFF).astype(np.uint16, copy=False)
                y = ((words >> 14) & 0x3FFF).astype(np.uint16, copy=False)
                p = (((words >> 28) & 0xF) > 0).astype(np.int8, copy=False)
                
                # Timestamps - need to get from source
                # For now, use the batch range timestamps
                t = np.linspace(
                    batch_range.start_ts_us,
                    batch_range.end_ts_us,
                    len(event_indexes),
                    dtype=np.int64
                )
                
                x_list.append(x)
                y_list.append(y)
                t_list.append(t)
                p_list.append(p)
        
        # Concatenate all events
        self.all_events = {
            'x': np.concatenate(x_list) if x_list else np.array([], dtype=np.uint16),
            'y': np.concatenate(y_list) if y_list else np.array([], dtype=np.uint16),
            't': np.concatenate(t_list) if t_list else np.array([], dtype=np.int64),
            'p': np.concatenate(p_list) if p_list else np.array([], dtype=np.int8)
        }
        
        total_events = len(self.all_events['x'])
        duration_us = self.all_events['t'][-1] - self.all_events['t'][0]
        duration_s = duration_us / 1e6
        
        print(f"Loaded {total_events:,} events")
        print(f"Duration: {duration_s:.2f} seconds")
        print(f"Event rate: {total_events/duration_s:.0f} events/sec")
        print(f"Batch size: {self.batch_size} events")
        print(f"Time window: {self.time_window_us/1000:.1f} ms")
    
    def get_next_batch(self):
        """
        Get next batch of events.
        
        Returns:
            EventBatch or None if no more events
        """
        if self.current_index >= len(self.all_events['x']):
            return None
        
        # Determine batch end index
        start_idx = self.current_index
        
        # Method 1: Use fixed batch size
        end_idx = min(start_idx + self.batch_size, len(self.all_events['x']))
        
        # Method 2: Could also use time window
        # start_time = self.all_events['t'][start_idx]
        # end_time = start_time + self.time_window_us
        # end_idx = np.searchsorted(self.all_events['t'], end_time)
        # end_idx = min(end_idx, start_idx + self.batch_size)  # Limit size
        
        # Extract batch
        batch = EventBatch(
            x_coords=self.all_events['x'][start_idx:end_idx],
            y_coords=self.all_events['y'][start_idx:end_idx],
            timestamps=self.all_events['t'][start_idx:end_idx],
            polarities=self.all_events['p'][start_idx:end_idx]
        )
        
        self.current_index = end_idx
        return batch
    
    def reset(self):
        """Reset to beginning of data."""
        self.current_index = 0
    
    def get_total_batches(self):
        """Get total number of batches."""
        return (len(self.all_events['x']) + self.batch_size - 1) // self.batch_size
    
    def get_progress(self):
        """Get progress percentage."""
        return (self.current_index / len(self.all_events['x'])) * 100


def load_events(dat_file):
    """
    Load all events from a .dat file.
    
    Args:
        dat_file: Path to .dat file
        
    Returns:
        Structured numpy array with fields: x, y, t, p
    """
    from evio.core.recording import open_dat
    
    # Open recording directly
    rec = open_dat(dat_file, width=1280, height=720)
    
    # Decode events from packed words
    from evio.core.decode import decode_cd_compact
    x, y, t, p = decode_cd_compact(rec.event_words, rec.order)
    
    # Create structured array
    events = np.zeros(len(x), dtype=[
        ('x', np.uint16),
        ('y', np.uint16),
        ('t', np.uint32),
        ('p', np.int8)
    ])
    
    events['x'] = x
    events['y'] = y
    events['t'] = t
    events['p'] = p
    
    return events


if __name__ == "__main__":
    # Test the event loader
    import sys
    
    if len(sys.argv) > 1:
        dat_file = sys.argv[1]
    else:
        dat_file = "../data/fan/fan_const_rpm.dat"
    
    loader = EventLoader(dat_file, batch_size=500)
    
    print(f"\nTotal batches: {loader.get_total_batches()}")
    print("\nFirst 5 batches:")
    
    for i in range(5):
        batch = loader.get_next_batch()
        if batch:
            print(f"  {i+1}. {batch}")
            print(f"     Polarities: {np.sum(batch.polarities)} positive, {batch.count - np.sum(batch.polarities)} negative")
        else:
            break
