"""
UART communication module for streaming event data to STM32
and receiving processed features.
"""
import serial
import struct
import numpy as np
import time


class FeatureData:
    """Container for features received from STM32."""
    def __init__(self, pos_count, neg_count, centroid_x, centroid_y, motion_x, motion_y):
        self.pos_count = pos_count
        self.neg_count = neg_count
        self.centroid_x = centroid_x
        self.centroid_y = centroid_y
        self.motion_x = motion_x
        self.motion_y = motion_y
    
    def __repr__(self):
        return (f"Features(pos={self.pos_count}, neg={self.neg_count}, "
                f"centroid=({self.centroid_x:.1f}, {self.centroid_y:.1f}), "
                f"motion=({self.motion_x:.1f}, {self.motion_y:.1f}))")


class STM32Communicator:
    """Handles serial communication with STM32."""
    
    def __init__(self, port, baudrate=115200, timeout=2.0):
        """
        Initialize UART connection.
        
        Args:
            port: Serial port (e.g., 'COM3' on Windows, '/dev/ttyUSB0' on Linux)
            baudrate: Communication speed
            timeout: Read timeout in seconds
        """
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.ser = None
        self.stats = {
            'batches_sent': 0,
            'batches_received': 0,
            'bytes_sent': 0,
            'bytes_received': 0,
            'errors': 0
        }
    
    def connect(self):
        """Open serial connection."""
        try:
            self.ser = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=self.timeout,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE
            )
            time.sleep(2)  # Wait for STM32 to reset
            print(f"Connected to {self.port} at {self.baudrate} baud")
            
            # Flush buffers
            self.ser.reset_input_buffer()
            self.ser.reset_output_buffer()
            
            return True
        except serial.SerialException as e:
            print(f"Failed to connect: {e}")
            return False
    
    def disconnect(self):
        """Close serial connection."""
        if self.ser and self.ser.is_open:
            self.ser.close()
            print("Disconnected")
    
    def send_batch(self, batch):
        """
        Send event batch to STM32.
        
        Protocol:
            [SYNC:4] [COUNT:4] [X_COORDS] [Y_COORDS] [TIMESTAMPS] [POLARITIES]
        
        Args:
            batch: EventBatch object
        
        Returns:
            True if successful
        """
        if not self.ser or not self.ser.is_open:
            return False
        
        try:
            # Sync marker (little-endian 32-bit: 0x544E5645 = 'EVNT')
            sync = struct.pack('<I', 0x544E5645)
            self.ser.write(sync)
            
            # Event count
            count_bytes = struct.pack('<I', batch.count)
            self.ser.write(count_bytes)
            
            # X coordinates (uint16)
            self.ser.write(batch.x_coords.tobytes())
            
            # Y coordinates (uint16)
            self.ser.write(batch.y_coords.tobytes())
            
            # Timestamps (int64) - send as uint32 for simplicity
            # Convert microseconds to uint32 (relative to first event)
            if batch.count > 0:
                t_relative = (batch.timestamps - batch.timestamps[0]).astype(np.uint32)
                self.ser.write(t_relative.tobytes())
            
            # Polarities (int8)
            self.ser.write(batch.polarities.tobytes())
            
            self.stats['batches_sent'] += 1
            self.stats['bytes_sent'] += 8 + batch.count * (2 + 2 + 4 + 1)  # sync + count + data
            
            return True
            
        except serial.SerialException as e:
            print(f"Send error: {e}")
            self.stats['errors'] += 1
            return False
    
    def receive_features(self):
        """
        Receive processed features from STM32.
        
        Protocol:
            [SYNC:4] [POS_COUNT:4] [NEG_COUNT:4] [CENTROID_X:4f] [CENTROID_Y:4f] 
            [MOTION_X:4f] [MOTION_Y:4f]
        
        Returns:
            FeatureData or None if error
        """
        if not self.ser or not self.ser.is_open:
            return None
        
        try:
            # Wait for sync marker (little-endian 0x54414546 = 'FEAT')
            sync_bytes = self.ser.read(4)
            if len(sync_bytes) != 4:
                print(f"Warning: Invalid sync marker: {sync_bytes}")
                self.stats['errors'] += 1
                return None
            
            sync_val = struct.unpack('<I', sync_bytes)[0]
            if sync_val != 0x54414546:
                print(f"Warning: Invalid sync value: 0x{sync_val:08X} (expected 0x54414546)")
                self.stats['errors'] += 1
                return None
            
            # Read feature data (6 values: 2 uint32 + 4 float)
            data = self.ser.read(24)
            if len(data) != 24:
                print(f"Warning: Incomplete data received ({len(data)} bytes)")
                self.stats['errors'] += 1
                return None
            
            # Unpack: 2 unsigned ints + 4 floats
            pos_count, neg_count, cx, cy, mx, my = struct.unpack('<IIffff', data)
            
            self.stats['batches_received'] += 1
            self.stats['bytes_received'] += 28
            
            return FeatureData(pos_count, neg_count, cx, cy, mx, my)
            
        except serial.SerialException as e:
            print(f"Receive error: {e}")
            self.stats['errors'] += 1
            return None
        except struct.error as e:
            print(f"Unpack error: {e}")
            self.stats['errors'] += 1
            return None
    
    def send_and_receive(self, batch):
        """
        Send batch and receive features in one call.
        
        Args:
            batch: EventBatch object
        
        Returns:
            FeatureData or None
        """
        if self.send_batch(batch):
            # Give STM32 time to process (especially important for slow polling loops)
            time.sleep(0.05)  # 50ms should be enough for small batches
            return self.receive_features()
        return None
    
    def get_stats(self):
        """Get communication statistics."""
        return self.stats.copy()
    
    def reset_stats(self):
        """Reset statistics."""
        self.stats = {
            'batches_sent': 0,
            'batches_received': 0,
            'bytes_sent': 0,
            'bytes_received': 0,
            'errors': 0
        }


if __name__ == "__main__":
    # Test communication (requires STM32 connected)
    import sys
    
    port = sys.argv[1] if len(sys.argv) > 1 else 'COM3'
    
    comm = STM32Communicator(port)
    
    if comm.connect():
        print("Connection successful!")
        print("Waiting for STM32 ready...")
        time.sleep(1)
        
        # Create dummy batch for testing
        from event_loader import EventBatch
        import numpy as np
        
        dummy_batch = EventBatch(
            x_coords=np.array([100, 200, 300], dtype=np.uint16),
            y_coords=np.array([150, 250, 350], dtype=np.uint16),
            timestamps=np.array([1000000, 1001000, 1002000], dtype=np.int64),
            polarities=np.array([1, 0, 1], dtype=np.int8)
        )
        
        print(f"\nSending test batch: {dummy_batch}")
        features = comm.send_and_receive(dummy_batch)
        
        if features:
            print(f"Received: {features}")
        else:
            print("No response received")
        
        print(f"\nStats: {comm.get_stats()}")
        comm.disconnect()
