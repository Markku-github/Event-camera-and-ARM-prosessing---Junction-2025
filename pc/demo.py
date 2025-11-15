#!/usr/bin/env python3
"""
Main demo script for Event Camera + ARM Tech Challenge.
Integrates event loading, UART communication, and real-time visualization.

Usage:
    python demo.py --port COM3 --data ../data/fan/fan_const_rpm.dat
    python demo.py --port COM3 --data ../data/fan/fan_const_rpm.dat --batch-size 500 --baudrate 115200
"""
import argparse
import sys
import os
import time

# Add evio to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'evio', 'src'))

from event_loader import EventLoader
from uart_comm import STM32Communicator
from visualizer import RealtimeVisualizer


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description='Event Camera + ARM Processing Demo',
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    
    parser.add_argument(
        '--port',
        type=str,
        default='COM3',
        help='Serial port for STM32 connection (e.g., COM3, /dev/ttyUSB0)'
    )
    
    parser.add_argument(
        '--data',
        type=str,
        default='../data/fan/fan_const_rpm.dat',
        help='Path to .dat event camera data file'
    )
    
    parser.add_argument(
        '--batch-size',
        type=int,
        default=1000,
        help='Number of events per batch'
    )
    
    parser.add_argument(
        '--baudrate',
        type=int,
        default=115200,
        help='UART baud rate'
    )
    
    parser.add_argument(
        '--window-size',
        type=int,
        default=50,
        help='Number of data points to display in visualization'
    )
    
    parser.add_argument(
        '--no-viz',
        action='store_true',
        help='Disable real-time visualization (for testing)'
    )
    
    parser.add_argument(
        '--loop',
        action='store_true',
        help='Loop the dataset continuously'
    )
    
    return parser.parse_args()


def main():
    """Main demo loop."""
    args = parse_args()
    
    print("=" * 70)
    print("  EVENT CAMERA + ARM ASSEMBLY PROCESSING DEMO")
    print("=" * 70)
    print()
    
    # Resolve data path
    data_path = os.path.join(os.path.dirname(__file__), args.data)
    if not os.path.exists(data_path):
        print(f"ERROR: Data file not found: {data_path}")
        return 1
    
    try:
        # Initialize event loader
        print("=" * 70)
        print("STEP 1: Loading event camera data")
        print("=" * 70)
        loader = EventLoader(
            dat_file_path=data_path,
            batch_size=args.batch_size,
            time_window_us=10000
        )
        total_batches = loader.get_total_batches()
        print()
        
        # Initialize STM32 communication
        print("=" * 70)
        print("STEP 2: Connecting to STM32")
        print("=" * 70)
        comm = STM32Communicator(
            port=args.port,
            baudrate=args.baudrate,
            timeout=5.0
        )
        
        if not comm.connect():
            print("ERROR: Failed to connect to STM32")
            print(f"Please check:")
            print(f"  - STM32 is connected to {args.port}")
            print(f"  - Firmware is flashed and running")
            print(f"  - No other program is using the port")
            return 1
        
        print("Waiting for STM32 to initialize...")
        time.sleep(2)
        print("STM32 ready!")
        print()
        
        # Initialize visualization
        viz = None
        if not args.no_viz:
            print("=" * 70)
            print("STEP 3: Starting real-time visualization")
            print("=" * 70)
            viz = RealtimeVisualizer(window_size=args.window_size)
            viz.show()
            print("Visualization window opened")
            print()
        
        # Main processing loop
        print("=" * 70)
        print("STEP 4: Starting event processing pipeline")
        print("=" * 70)
        print(f"Total batches to process: {total_batches}")
        print("Press Ctrl+C to stop")
        print("=" * 70)
        print()
        
        batch_count = 0
        start_time = time.time()
        last_print_time = start_time
        
        while True:
            batch = loader.get_next_batch()
            
            if batch is None:
                # End of data
                if args.loop:
                    print("\nRestarting dataset loop...")
                    loader.reset()
                    continue
                else:
                    print("\nAll batches processed!")
                    break
            
            batch_count += 1
            
            # Send batch and receive features
            features = comm.send_and_receive(batch)
            
            if features is None:
                print(f"\nWarning: No response for batch {batch_count}")
                continue
            
            # Update visualization
            if viz:
                viz.update(features)
            
            # Print progress periodically
            current_time = time.time()
            if current_time - last_print_time >= 2.0:  # Every 2 seconds
                elapsed = current_time - start_time
                progress = loader.get_progress()
                batches_per_sec = batch_count / elapsed if elapsed > 0 else 0
                
                print(f"Progress: {progress:5.1f}% | Batch: {batch_count:4d}/{total_batches} | "
                      f"Rate: {batches_per_sec:5.1f} batches/s | {features}")
                
                last_print_time = current_time
        
        # Final statistics
        elapsed_time = time.time() - start_time
        stats = comm.get_stats()
        
        print()
        print("=" * 70)
        print("PROCESSING COMPLETE")
        print("=" * 70)
        print(f"Total batches processed:  {batch_count}")
        print(f"Total time:               {elapsed_time:.2f} seconds")
        print(f"Average rate:             {batch_count/elapsed_time:.1f} batches/second")
        print()
        print("Communication Statistics:")
        print(f"  Batches sent:           {stats['batches_sent']}")
        print(f"  Batches received:       {stats['batches_received']}")
        print(f"  Bytes sent:             {stats['bytes_sent']:,}")
        print(f"  Bytes received:         {stats['bytes_received']:,}")
        print(f"  Errors:                 {stats['errors']}")
        print("=" * 70)
        
        # Keep visualization open
        if viz:
            print("\nVisualization window is still open.")
            print("Close the window or press Ctrl+C to exit.")
            try:
                while True:
                    time.sleep(0.1)
            except KeyboardInterrupt:
                pass
        
        return 0
        
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        return 0
        
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        return 1
        
    finally:
        # Cleanup
        if comm:
            comm.disconnect()
        if viz:
            viz.close()
        print("\nDemo finished.")


if __name__ == "__main__":
    sys.exit(main())
