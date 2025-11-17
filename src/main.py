#!/usr/bin/env python3
"""Main entry point for baseline monitoring system."""

import sys
import argparse
from pathlib import Path

# Add src directory to path for direct execution
if __name__ == '__main__':
    src_dir = Path(__file__).parent
    if str(src_dir) not in sys.path:
        sys.path.insert(0, str(src_dir))


def print_banner():
    """Print application banner."""
    print("\n" + "="*60)
    print("📊 BASELINE MONITORING SYSTEM")
    print("="*60)
    print("Choose an application to run:")
    print("  1. Data Logger    - Collect telemetry to CSV")
    print("  2. Web Dashboard  - Real-time web interface")
    print("  3. Analyze Data   - Generate analysis plots")
    print("="*60 + "\n")


def run_data_logger():
    """Run the data logger application."""
    from apps.data_logger import DataLogger
    logger = DataLogger()
    logger.run()


def run_dashboard():
    """Run the web dashboard application."""
    from apps.baseline_dashboard import app
    from core import Settings
    
    print("="*60)
    print(f"🌐 Starting Web Dashboard")
    print(f"   URL: http://{Settings.FLASK_HOST}:{Settings.FLASK_PORT}")
    print("="*60 + "\n")
    
    app.run(
        host=Settings.FLASK_HOST,
        port=Settings.FLASK_PORT,
        debug=False
    )


def run_analyzer(device_id='all'):
    """Run the baseline data analyzer."""
    from tools.analyze_baseline import analyze_baseline
    
    print(f"\n🔍 Running Baseline Analyzer for {device_id}...")
    analyze_baseline(device_id)


def main():
    """Main entry point with command-line interface."""
    parser = argparse.ArgumentParser(
        description='Baseline Monitoring System',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  uv run main.py                    # Interactive mode
  uv run main.py --logger           # Run data logger
  uv run main.py --dashboard        # Run web dashboard
  uv run main.py --analyze          # Analyze collected data
        '''
    )
    
    parser.add_argument('--logger', action='store_true',
                       help='Run the data logger')
    parser.add_argument('--dashboard', action='store_true',
                       help='Run the web dashboard')
    parser.add_argument('--analyze', nargs='?', const='all', metavar='DEVICE_ID',
                       help='Analyze baseline data (optionally specify device ID or "all")')
    
    args = parser.parse_args()
    
    # If specific mode is requested, run it
    if args.logger:
        run_data_logger()
    elif args.dashboard:
        run_dashboard()
    elif args.analyze is not None:
        run_analyzer(args.analyze)
    else:
        # Interactive mode
        print_banner()
        
        while True:
            try:
                choice = input("Enter choice (1-3, or 'q' to quit): ").strip()
                
                if choice.lower() in ['q', 'quit', 'exit']:
                    print("👋 Goodbye!")
                    sys.exit(0)
                elif choice == '1':
                    run_data_logger()
                    break
                elif choice == '2':
                    run_dashboard()
                    break
                elif choice == '3':
                    run_analyzer()
                    break
                else:
                    print("❌ Invalid choice. Please enter 1, 2, 3, or 'q'")
            except KeyboardInterrupt:
                print("\n\n👋 Goodbye!")
                sys.exit(0)
            except EOFError:
                print("\n\n👋 Goodbye!")
                sys.exit(0)


if __name__ == "__main__":
    main()
