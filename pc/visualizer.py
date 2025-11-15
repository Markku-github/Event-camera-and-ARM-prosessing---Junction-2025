"""
Real-time visualization module for event camera processing results.
"""
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from collections import deque
import numpy as np
import time


class RealtimeVisualizer:
    """Displays event processing results in real-time."""
    
    def __init__(self, window_size=50):
        """
        Initialize visualizer.
        
        Args:
            window_size: Number of data points to display in plots
        """
        self.window_size = window_size
        
        # Data buffers
        self.times = deque(maxlen=window_size)
        self.pos_counts = deque(maxlen=window_size)
        self.neg_counts = deque(maxlen=window_size)
        self.motion_x = deque(maxlen=window_size)
        self.motion_y = deque(maxlen=window_size)
        self.motion_mag = deque(maxlen=window_size)
        
        self.start_time = time.time()
        self.batch_count = 0
        
        # Current values for text display
        self.current_pos = 0
        self.current_neg = 0
        self.current_motion_x = 0.0
        self.current_motion_y = 0.0
        self.current_centroid_x = 0.0
        self.current_centroid_y = 0.0
        
        # Setup matplotlib
        self.setup_plot()
    
    def setup_plot(self):
        """Create matplotlib figure and subplots."""
        plt.ion()  # Interactive mode
        
        self.fig = plt.figure(figsize=(14, 8))
        self.fig.suptitle('Event Camera Processing - Real-time Results', fontsize=16, fontweight='bold')
        
        # Create grid layout
        gs = self.fig.add_gridspec(3, 2, hspace=0.3, wspace=0.3)
        
        # 1. Polarity counts over time
        self.ax_polarity = self.fig.add_subplot(gs[0, :])
        self.ax_polarity.set_title('Event Polarity Counts')
        self.ax_polarity.set_xlabel('Time (s)')
        self.ax_polarity.set_ylabel('Event Count')
        self.ax_polarity.grid(True, alpha=0.3)
        self.line_pos, = self.ax_polarity.plot([], [], 'g-', label='Positive (ON)', linewidth=2)
        self.line_neg, = self.ax_polarity.plot([], [], 'r-', label='Negative (OFF)', linewidth=2)
        self.ax_polarity.legend()
        
        # 2. Motion vector magnitude
        self.ax_motion_mag = self.fig.add_subplot(gs[1, 0])
        self.ax_motion_mag.set_title('Motion Magnitude')
        self.ax_motion_mag.set_xlabel('Time (s)')
        self.ax_motion_mag.set_ylabel('Magnitude (pixels)')
        self.ax_motion_mag.grid(True, alpha=0.3)
        self.line_mag, = self.ax_motion_mag.plot([], [], 'b-', linewidth=2)
        
        # 3. Motion vector XY components
        self.ax_motion_xy = self.fig.add_subplot(gs[1, 1])
        self.ax_motion_xy.set_title('Motion Vector Components')
        self.ax_motion_xy.set_xlabel('Time (s)')
        self.ax_motion_xy.set_ylabel('Displacement (pixels)')
        self.ax_motion_xy.grid(True, alpha=0.3)
        self.line_mx, = self.ax_motion_xy.plot([], [], 'c-', label='X', linewidth=2)
        self.line_my, = self.ax_motion_xy.plot([], [], 'm-', label='Y', linewidth=2)
        self.ax_motion_xy.legend()
        
        # 4. Current status text display
        self.ax_status = self.fig.add_subplot(gs[2, :])
        self.ax_status.axis('off')
        self.status_text = self.ax_status.text(0.5, 0.5, '', 
                                              ha='center', va='center',
                                              fontsize=14, family='monospace',
                                              bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        
        plt.tight_layout()
    
    def update(self, features):
        """
        Update visualization with new feature data.
        
        Args:
            features: FeatureData object from STM32
        """
        self.batch_count += 1
        current_time = time.time() - self.start_time
        
        # Update buffers
        self.times.append(current_time)
        self.pos_counts.append(features.pos_count)
        self.neg_counts.append(features.neg_count)
        self.motion_x.append(features.motion_x)
        self.motion_y.append(features.motion_y)
        
        # Calculate motion magnitude
        mag = np.sqrt(features.motion_x**2 + features.motion_y**2)
        self.motion_mag.append(mag)
        
        # Update current values
        self.current_pos = features.pos_count
        self.current_neg = features.neg_count
        self.current_motion_x = features.motion_x
        self.current_motion_y = features.motion_y
        self.current_centroid_x = features.centroid_x
        self.current_centroid_y = features.centroid_y
        
        # Update plots
        self._update_plots()
    
    def _update_plots(self):
        """Refresh all plots with current data."""
        times_array = np.array(self.times)
        
        # Update polarity plot
        self.line_pos.set_data(times_array, np.array(self.pos_counts))
        self.line_neg.set_data(times_array, np.array(self.neg_counts))
        self.ax_polarity.relim()
        self.ax_polarity.autoscale_view()
        
        # Update motion magnitude plot
        self.line_mag.set_data(times_array, np.array(self.motion_mag))
        self.ax_motion_mag.relim()
        self.ax_motion_mag.autoscale_view()
        
        # Update motion XY plot
        self.line_mx.set_data(times_array, np.array(self.motion_x))
        self.line_my.set_data(times_array, np.array(self.motion_y))
        self.ax_motion_xy.relim()
        self.ax_motion_xy.autoscale_view()
        
        # Update status text
        direction = self._get_direction_arrow()
        total_events = self.current_pos + self.current_neg
        
        status = (
            f"╔═══════════════════════════════════════════════════════════════╗\n"
            f"║  BATCH: {self.batch_count:6d}  │  TOTAL EVENTS: {total_events:6d}           ║\n"
            f"╠═══════════════════════════════════════════════════════════════╣\n"
            f"║  Positive Events:  {self.current_pos:6d}  ({self.current_pos/max(total_events,1)*100:5.1f}%)           ║\n"
            f"║  Negative Events:  {self.current_neg:6d}  ({self.current_neg/max(total_events,1)*100:5.1f}%)           ║\n"
            f"╠═══════════════════════════════════════════════════════════════╣\n"
            f"║  Centroid: ({self.current_centroid_x:7.1f}, {self.current_centroid_y:7.1f})                  ║\n"
            f"║  Motion:   ({self.current_motion_x:+7.1f}, {self.current_motion_y:+7.1f})  {direction:^10s}   ║\n"
            f"╚═══════════════════════════════════════════════════════════════╝"
        )
        
        self.status_text.set_text(status)
        
        # Refresh display
        self.fig.canvas.draw()
        self.fig.canvas.flush_events()
        plt.pause(0.001)
    
    def _get_direction_arrow(self):
        """Get directional indicator based on motion vector."""
        mx = self.current_motion_x
        my = self.current_motion_y
        mag = np.sqrt(mx**2 + my**2)
        
        if mag < 1.0:
            return "●"  # Stationary
        
        # Calculate angle (0 = right, 90 = up, etc.)
        angle = np.degrees(np.arctan2(-my, mx))  # Negative Y because screen coords
        
        # Map to 8 directions
        if -22.5 <= angle < 22.5:
            return "→"
        elif 22.5 <= angle < 67.5:
            return "↗"
        elif 67.5 <= angle < 112.5:
            return "↑"
        elif 112.5 <= angle < 157.5:
            return "↖"
        elif angle >= 157.5 or angle < -157.5:
            return "←"
        elif -157.5 <= angle < -112.5:
            return "↙"
        elif -112.5 <= angle < -67.5:
            return "↓"
        elif -67.5 <= angle < -22.5:
            return "↘"
        else:
            return "●"
    
    def show(self):
        """Show the visualization window."""
        plt.show(block=False)
    
    def close(self):
        """Close visualization window."""
        plt.close(self.fig)
    
    def save_snapshot(self, filename):
        """Save current visualization to file."""
        self.fig.savefig(filename, dpi=150, bbox_inches='tight')
        print(f"Snapshot saved: {filename}")


if __name__ == "__main__":
    # Test visualization with simulated data
    from uart_comm import FeatureData
    import time
    
    viz = RealtimeVisualizer(window_size=30)
    viz.show()
    
    print("Running visualization test with simulated data...")
    print("Close the window to exit.")
    
    try:
        for i in range(100):
            # Simulate features
            t = i * 0.1
            pos = int(400 + 100 * np.sin(t))
            neg = int(300 + 80 * np.cos(t))
            cx = 640 + 50 * np.sin(t * 0.5)
            cy = 360 + 50 * np.cos(t * 0.5)
            mx = 10 * np.sin(t * 0.3)
            my = 10 * np.cos(t * 0.3)
            
            features = FeatureData(pos, neg, cx, cy, mx, my)
            viz.update(features)
            
            time.sleep(0.1)
    except KeyboardInterrupt:
        print("\nInterrupted")
    
    viz.close()
