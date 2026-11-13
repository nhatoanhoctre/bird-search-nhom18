"""All project paths are derived from this folder, never from the working directory."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATASET = ROOT / 'dataset'
DATABASE = ROOT / 'database' / 'birds.sqlite3'
RESULTS = ROOT / 'results'
RUNTIME = ROOT / 'runtime'
RAW_IMAGES = ROOT / 'data' / 'raw'
CROPPED_IMAGES = ROOT / 'data' / 'cropped'
GRABCUT_PREVIEWS = ROOT / 'data' / 'result_grabcut'
ANNOTATIONS = ROOT / 'data' / 'annotations'
PREPROCESS_OUTPUT = ROOT / 'preprocess_output'
FEATURE_DIMENSION = 1460
IMAGE_SIZE = (300, 300)
TOP_K = 5

def relative_path(path):
    path = Path(path).resolve()
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)
