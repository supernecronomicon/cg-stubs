"""Run the existing owned scheduler exercise in the SDK static cook mode."""
from pathlib import Path
import runpy
import sys

sys.argv.append('--static')
runpy.run_path(str(Path(__file__).with_name('local_scheduler_native.py')), run_name='__main__')
