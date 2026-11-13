"""Resolve project modules; dependencies come from the Python environment."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent
WORK = ROOT / 'results'
for folder in [ROOT / 'scripts', ROOT / 'src', ROOT]:
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
