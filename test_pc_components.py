"""
Test PC-Side Demo Components

This script tests all PC-side components independently
before attempting to connect to STM32.
"""

import sys
import os

def test_imports():
    """Test that all required modules can be imported"""
    print("Testing imports...")
    errors = []
    
    try:
        import numpy
        print("  ✓ numpy")
    except ImportError as e:
        errors.append(f"numpy: {e}")
    
    try:
        import serial
        print("  ✓ pyserial")
    except ImportError as e:
        errors.append(f"pyserial: {e}")
    
    try:
        import matplotlib
        print("  ✓ matplotlib")
    except ImportError as e:
        errors.append(f"matplotlib: {e}")
    
    try:
        from evio.source.dat_file import DatFileSource
        print("  ✓ evio library")
    except ImportError as e:
        errors.append(f"evio: {e}")
    
    if errors:
        print("\n❌ Import errors found:")
        for err in errors:
            print(f"  - {err}")
        print("\nInstall missing packages:")
        print("  pip install -r requirements.txt")
        return False
    
    print("✓ All imports successful\n")
    return True


def test_event_loader():
    """Test event loading functionality"""
    print("Testing event loader...")
    
    try:
        from pc.event_loader import EventDataLoader
        
        # Check if data file exists
        test_file = "data/fan/fan_const_rpm.dat"
        if not os.path.exists(test_file):
            print(f"  ⚠ Test data file not found: {test_file}")
            print("  (This is OK if you have other data files)")
            return True
        
        # Try loading
        loader = EventDataLoader(test_file, batch_size=100)
        print(f"  ✓ Loaded: {test_file}")
        
        # Try getting a batch
        batch = loader.get_next_batch()
        if batch:
            print(f"  ✓ Got batch with {len(batch.x_coords)} events")
            print(f"    X range: {batch.x_coords.min()}-{batch.x_coords.max()}")
            print(f"    Y range: {batch.y_coords.min()}-{batch.y_coords.max()}")
            print(f"    Polarities: {batch.polarities.sum()} positive, {len(batch.polarities) - batch.polarities.sum()} negative")
        else:
            print("  ⚠ No batch received (empty file?)")
        
        print("✓ Event loader working\n")
        return True
        
    except Exception as e:
        print(f"  ❌ Error: {e}\n")
        return False


def test_uart_protocol():
    """Test UART protocol encoding/decoding"""
    print("Testing UART protocol...")
    
    try:
        from pc.uart_comm import UARTCommunicator
        import numpy as np
        
        class FakeSerial:
            """Mock serial port for testing"""
            def __init__(self):
                self.written = []
            
            def write(self, data):
                self.written.append(data)
                return len(data)
            
            def read(self, size):
                # Return fake feature data
                import struct
                sync = b'FEAT'
                pos = struct.pack('<I', 100)
                neg = struct.pack('<I', 50)
                cx = struct.pack('<f', 320.5)
                cy = struct.pack('<f', 240.3)
                mx = struct.pack('<f', 10.2)
                my = struct.pack('<f', -5.7)
                return sync + pos + neg + cx + cy + mx + my
            
            def close(self):
                pass
        
        # Create communicator with fake serial
        comm = UARTCommunicator(None)
        comm.serial = FakeSerial()
        
        # Test sending
        from pc.event_loader import EventBatch
        batch = EventBatch(
            x_coords=np.array([100, 200, 300], dtype=np.uint16),
            y_coords=np.array([50, 100, 150], dtype=np.uint16),
            timestamps=np.array([1000, 2000, 3000], dtype=np.int64),
            polarities=np.array([1, 0, 1], dtype=np.int8)
        )
        
        comm.send_event_batch(batch)
        print(f"  ✓ Sent batch: {len(comm.serial.written)} packets")
        
        # Test receiving
        features = comm.receive_features()
        if features:
            print(f"  ✓ Received features: pos={features['pos_count']}, neg={features['neg_count']}")
            print(f"    Centroid: ({features['centroid_x']:.1f}, {features['centroid_y']:.1f})")
            print(f"    Motion: ({features['motion_x']:.1f}, {features['motion_y']:.1f})")
        
        print("✓ UART protocol working\n")
        return True
        
    except Exception as e:
        print(f"  ❌ Error: {e}\n")
        import traceback
        traceback.print_exc()
        return False


def test_visualizer():
    """Test visualization initialization"""
    print("Testing visualizer...")
    
    try:
        from pc.visualizer import RealtimeVisualizer
        
        # Just test that it can be created
        viz = RealtimeVisualizer(window_size=100)
        print("  ✓ Visualizer created")
        print(f"  ✓ Window size: {viz.window_size}")
        
        # Don't actually show the plot in test
        # viz.setup_plot()  # This would open matplotlib window
        
        print("✓ Visualizer working\n")
        return True
        
    except Exception as e:
        print(f"  ❌ Error: {e}\n")
        return False


def list_serial_ports():
    """List available serial ports"""
    print("Available serial ports:")
    
    try:
        import serial.tools.list_ports
        ports = list(serial.tools.list_ports.comports())
        
        if not ports:
            print("  ⚠ No serial ports found")
            print("  Make sure STM32 board is connected")
        else:
            for port in ports:
                print(f"  • {port.device}")
                if port.description:
                    print(f"    {port.description}")
        
        print()
        
    except Exception as e:
        print(f"  ❌ Error: {e}\n")


def check_data_files():
    """Check available data files"""
    print("Available data files:")
    
    data_dirs = ['data/fan', 'data/drone_idle', 'data/drone_moving', 'data/fred-0', 'data/fred-1']
    found_files = []
    
    for dir_path in data_dirs:
        if os.path.exists(dir_path):
            for file in os.listdir(dir_path):
                if file.endswith('.dat'):
                    full_path = os.path.join(dir_path, file)
                    size_mb = os.path.getsize(full_path) / (1024 * 1024)
                    found_files.append((full_path, size_mb))
                    print(f"  • {full_path} ({size_mb:.1f} MB)")
    
    if not found_files:
        print("  ⚠ No .dat files found in data/ directories")
        print("  Download from: https://github.com/ahtihelminen/evio")
    
    print()


def main():
    """Run all tests"""
    print("=" * 60)
    print("PC-Side Demo Component Tests")
    print("=" * 60)
    print()
    
    results = []
    
    # Test 1: Imports
    results.append(("Imports", test_imports()))
    
    if not results[-1][1]:
        print("⚠ Cannot continue without required packages")
        sys.exit(1)
    
    # Test 2: Event loader
    results.append(("Event Loader", test_event_loader()))
    
    # Test 3: UART protocol
    results.append(("UART Protocol", test_uart_protocol()))
    
    # Test 4: Visualizer
    results.append(("Visualizer", test_visualizer()))
    
    # Info: Serial ports
    list_serial_ports()
    
    # Info: Data files
    check_data_files()
    
    # Summary
    print("=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    for name, passed in results:
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"  {status}: {name}")
    
    all_passed = all(r[1] for r in results)
    
    if all_passed:
        print("\n✓ All tests passed!")
        print("\nPC-side components are ready.")
        print("\nNext steps:")
        print("  1. Complete STM32 HAL integration (see QUICK_START_HAL.md)")
        print("  2. Flash firmware to board")
        print("  3. Run: python pc/demo.py --port COM<X> --data data/fan/fan_const_rpm.dat")
    else:
        print("\n⚠ Some tests failed. Fix errors above before proceeding.")
    
    print()


if __name__ == "__main__":
    main()
