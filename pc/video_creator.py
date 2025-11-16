"""
Event Camera Video Creator with STM32 Processing

This script:
1. Sends event data to STM32 via UART
2. Receives processed features (polarity, centroid, motion)
3. Creates a video visualization showing:
   - Event density heatmap
   - Centroid position as a dot
   - Motion vector as an arrow
   - Polarity information as colors
"""

import numpy as np
import cv2
import sys
import time
from pathlib import Path

# Import existing modules
from event_loader import EventLoader
from uart_comm import STM32Communicator

# Import RPM analyzer
sys.path.insert(0, str(Path(__file__).parent.parent / 'scripts'))
from rpm_analyzer import RPMAnalyzer

class VideoCreator:
    def __init__(self, width=1280, height=720, fps=30, num_blades=3):
        self.width = width
        self.height = height
        self.fps = fps
        self.fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        
        # Initialize RPM analyzer
        self.rpm_analyzer = RPMAnalyzer(
            num_blades=num_blades,
            window_size=200,  # Keep more history
            update_interval=1   # Update RPM every window
        )
        
        # Time-window aggregation for RPM (to capture blade rotations)
        self.time_window_ms = 10.0  # 10ms windows to capture blade movement
        self.current_window_start = None
        self.current_window_polarity_sum = 0
        self.current_window_count = 0
        
    def create_frame(self, events, features, frame_num):
        """Create a single video frame from events and STM32 features"""
        # Create RGB frame (black background)
        frame = np.zeros((self.height, self.width, 3), dtype=np.uint8)
        
        # 1. Draw event density heatmap
        if events is not None and len(events) > 0:
            # Create heatmap with maximum brightness for drone videos
            for event in events:
                x, y = int(event['x']), int(event['y'])
                if 0 <= x < self.width and 0 <= y < self.height:
                    # Positive events = red, negative = blue (max brightness)
                    if event['p'] > 0:
                        frame[y, x, 2] = 255  # Red channel at max
                    else:
                        frame[y, x, 0] = 255  # Blue channel at max
        
        # 2. Draw centroid from STM32
        if features is not None:
            cx, cy = int(features.centroid_x), int(features.centroid_y)
            if 0 <= cx < self.width and 0 <= cy < self.height:
                # Draw large green circle for centroid
                cv2.circle(frame, (cx, cy), 20, (0, 255, 0), 4)  # Outer ring
                cv2.circle(frame, (cx, cy), 8, (0, 255, 0), -1)  # Center dot
        
        # 3. Draw motion vector from STM32
        if features is not None and (features.motion_x != 0 or features.motion_y != 0):
            cx, cy = int(features.centroid_x), int(features.centroid_y)
            mx, my = features.motion_x, features.motion_y
            
            # Scale motion vector for visibility
            scale = 2.0
            end_x = int(cx + mx * scale)
            end_y = int(cy + my * scale)
            
            # Draw yellow arrow
            cv2.arrowedLine(frame, (cx, cy), (end_x, end_y), 
                          (0, 255, 255), 3, tipLength=0.3)
        
        # 4. Draw info overlay
        if features is not None:
            # Polarity counts
            pos = features.pos_count
            neg = features.neg_count
            
            # Get RPM if available
            rpm_data = self.rpm_analyzer.get_rpm()
            if rpm_data:
                rpm_text = f"RPM: {rpm_data['rpm']:.0f}"
                confidence_text = f"Conf: {rpm_data['confidence']:.2f}"
            else:
                rpm_text = "RPM: ---"
                confidence_text = ""
            
            info_text = [
                f"Frame: {frame_num}",
                f"Pos Events: {pos}",
                f"Neg Events: {neg}",
                f"Centroid: ({int(features.centroid_x)}, {int(features.centroid_y)})",
                f"Motion: ({features.motion_x:.1f}, {features.motion_y:.1f})",
                rpm_text,
                confidence_text
            ]
            
            # Draw black background for text
            box_height = 30 + len(info_text) * 25
            cv2.rectangle(frame, (10, 10), (400, box_height), (0, 0, 0), -1)
            cv2.rectangle(frame, (10, 10), (400, box_height), (0, 255, 0), 2)
            
            # Draw text
            y_offset = 30
            for text in info_text:
                cv2.putText(frame, text, (20, y_offset), 
                          cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
                y_offset += 25
        
        return frame
    
    def create_video(self, port, event_file, output_file, batch_size=20, max_batches=300):
        """
        Create video by sending events to STM32 and visualizing responses
        
        Args:
            port: COM port for STM32
            event_file: Path to .dat file with events
            output_file: Output video filename (.mp4)
            batch_size: Number of events per batch
            max_batches: Maximum batches to process (for video length control)
        """
        
        print("="*70)
        print("  EVENT CAMERA VIDEO CREATOR WITH STM32 PROCESSING")
        print("="*70)
        print()
        
        # Load events
        print(f"Loading events from: {event_file}")
        loader = EventLoader(event_file, batch_size=batch_size)
        print(f"Loaded {loader.get_total_batches()} batches")
        print()
        
        # Connect to STM32
        print(f"Connecting to STM32 on {port}...")
        stm32 = STM32Communicator(port)
        if not stm32.connect():
            print("ERROR: Failed to connect to STM32")
            return False
        print("Connected!")
        print()
        
        # Create video writer
        print(f"Creating video: {output_file}")
        print(f"Resolution: {self.width}x{self.height} @ {self.fps} fps")
        video = cv2.VideoWriter(output_file, self.fourcc, self.fps, 
                               (self.width, self.height))
        
        if not video.isOpened():
            print("ERROR: Could not open video writer")
            stm32.disconnect()
            return False
        
        print()
        print("Processing batches...")
        print("="*70)
        
        # Process events: accumulate multiple batches per frame for visibility
        num_frames = max_batches
        batches_per_frame = 100  # Accumulate 100 batches = 2000 events per frame
        features = None
        
        for frame_idx in range(num_frames):
            # Accumulate events from multiple batches
            accumulated_events = []
            
            for batch_num in range(batches_per_frame):
                event_batch = loader.get_next_batch()
                if event_batch is None:
                    break
                
                # Send to STM32 for processing (only last batch features will be used)
                features = stm32.send_and_receive(event_batch)
                
                if features is None and batch_num == 0:
                    # If first batch fails, skip this frame
                    print(f"Frame {frame_idx+1}: STM32 not responding, skipping...")
                    break
                
                # Aggregate batches into time windows for RPM analysis
                if features is not None and event_batch.count > 0:
                    # Get timestamp in milliseconds
                    last_timestamp_us = event_batch.timestamps[event_batch.count - 1]
                    timestamp_ms = last_timestamp_us / 1000.0
                    
                    # Initialize window on first batch
                    if self.current_window_start is None:
                        self.current_window_start = timestamp_ms
                        self.current_window_polarity_sum = 0
                        self.current_window_count = 0
                    
                    # Check if we need to start a new window
                    if timestamp_ms >= self.current_window_start + self.time_window_ms:
                        # Send aggregated window data to RPM analyzer
                        if self.current_window_count > 0:
                            avg_polarity = self.current_window_polarity_sum / self.current_window_count
                            window_center_us = (self.current_window_start + self.time_window_ms / 2) * 1000.0  # Convert ms to microseconds
                            print(f"[WINDOW] Closing window: {self.current_window_count} batches, avg_polarity={avg_polarity:.1f}, time={window_center_us/1e6:.3f}s")
                            self.rpm_analyzer.update(avg_polarity, window_center_us)
                        
                        # Start new window
                        self.current_window_start = timestamp_ms
                        self.current_window_polarity_sum = 0
                        self.current_window_count = 0
                    
                    # Add current batch to window
                    self.current_window_polarity_sum += features.pos_count
                    self.current_window_count += 1
                
                # Small delay to prevent overwhelming STM32 UART buffer
                time.sleep(0.002)  # 2ms delay between batches
                
                # Collect events for visualization
                for j in range(event_batch.count):
                    accumulated_events.append({
                        'x': event_batch.x_coords[j],
                        'y': event_batch.y_coords[j],
                        't': event_batch.timestamps[j],
                        'p': event_batch.polarities[j]
                    })
            
            if not accumulated_events:
                break
            
            # Convert accumulated events to numpy array
            batch_array = np.zeros(len(accumulated_events), dtype=[
                ('x', np.uint16),
                ('y', np.uint16),
                ('t', np.uint32),
                ('p', np.int8)
            ])
            for j, evt in enumerate(accumulated_events):
                batch_array[j] = (evt['x'], evt['y'], evt['t'], evt['p'])
            
            # Use features from last batch
            if features is None:
                from uart_comm import FeatureData
                features = FeatureData(0, 0, self.width//2, self.height//2, 0.0, 0.0)
            
            # Create frame with accumulated events
            frame = self.create_frame(batch_array, features, frame_idx+1)
            
            # Write frame
            video.write(frame)
            
            # Progress
            if (frame_idx + 1) % 10 == 0:
                progress = (frame_idx + 1) / num_frames * 100
                print(f"Progress: {progress:.1f}% | Frame: {frame_idx+1}/{num_frames} | "
                      f"Events: {len(accumulated_events)} | "
                      f"pos={features.pos_count}, neg={features.neg_count}, "
                      f"centroid=({int(features.centroid_x)}, {int(features.centroid_y)})")
        
        # Cleanup
        video.release()
        stm32.disconnect()
        
        print()
        print("="*70)
        print(f"✓ Video created: {output_file}")
        print(f"  Total frames: {num_frames}")
        print(f"  Duration: {num_frames / self.fps:.1f} seconds")
        print("="*70)
        
        return True


def main():
    if len(sys.argv) < 4:
        print("Usage: python video_creator.py <COM_PORT> <EVENT_FILE> <OUTPUT_VIDEO>")
        print()
        print("Example:")
        print("  python video_creator.py COM9 ../data/fan/fan_const_rpm.dat fan_video.mp4")
        print()
        print("Options:")
        print("  --batch-size N    Events per batch (default: 20)")
        print("  --max-batches N   Maximum batches to process (default: 300 = 10 sec)")
        print("  --fps N           Video framerate (default: 30)")
        print("  --blades N        Number of blades for RPM calculation (default: 3)")
        sys.exit(1)
    
    port = sys.argv[1]
    event_file = sys.argv[2]
    output_file = sys.argv[3]
    
    # Parse optional arguments
    batch_size = 20
    max_batches = 300
    fps = 30
    num_blades = 3  # Fan with 3 blades
    
    for i in range(4, len(sys.argv), 2):
        if sys.argv[i] == '--batch-size' and i+1 < len(sys.argv):
            batch_size = int(sys.argv[i+1])
        elif sys.argv[i] == '--max-batches' and i+1 < len(sys.argv):
            max_batches = int(sys.argv[i+1])
        elif sys.argv[i] == '--fps' and i+1 < len(sys.argv):
            fps = int(sys.argv[i+1])
        elif sys.argv[i] == '--blades' and i+1 < len(sys.argv):
            num_blades = int(sys.argv[i+1])
    
    # Check if event file exists
    if not Path(event_file).exists():
        print(f"ERROR: Event file not found: {event_file}")
        sys.exit(1)
    
    # Create video with event camera resolution
    creator = VideoCreator(width=1280, height=720, fps=fps, num_blades=num_blades)
    success = creator.create_video(port, event_file, output_file, 
                                   batch_size=batch_size, 
                                   max_batches=max_batches)
    
    if success:
        print()
        print(f"Done! Play video with: vlc {output_file}")
    else:
        print()
        print("Video creation failed!")
        sys.exit(1)


if __name__ == "__main__":
    main()
