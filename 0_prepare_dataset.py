"""Crop CUB images using their supplied boxes and the group's existing crop formula."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bootstrap
from prepare_dataset import main

if __name__ == '__main__':
    main()
