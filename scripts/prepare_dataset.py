"""A portable CLI around the original square-crop, 15% margin, and LANCZOS step."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bootstrap
import argparse
import json
from PIL import Image
from config import ROOT, RAW_IMAGES, ANNOTATIONS, RUNTIME
from prepare_query import prepare

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=RAW_IMAGES)
    parser.add_argument('--annotations', type=Path, default=ANNOTATIONS)
    parser.add_argument('--output', type=Path, default=RUNTIME / 'crop_demo')
    parser.add_argument('--limit', type=int, default=0, help='0 processes all annotated images')
    parser.add_argument('--mirror', action='store_true')
    args = parser.parse_args()
    source_root = args.input.resolve()
    output = args.output.resolve()
    if output == source_root or output.is_relative_to(source_root):
        raise ValueError('Output must be outside the source images.')
    if output.exists() and any(output.iterdir()):
        raise ValueError('Output is not empty. Choose a new folder to preserve existing images.')
    output.mkdir(parents=True, exist_ok=True)
    images = {int(line.split(maxsplit=1)[0]): line.split(maxsplit=1)[1].strip() for line in (args.annotations/'images.txt').read_text().splitlines()}
    boxes = {int(parts[0]): list(map(float, parts[1:])) for line in (args.annotations/'bounding_boxes.txt').read_text().splitlines() if (parts := line.split())}
    records = []
    for image_id, relative in images.items():
        if args.limit and len(records) >= args.limit:
            break
        source = source_root / relative
        if not source.is_file() or image_id not in boxes:
            continue
        target = output / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_suffix('.crop.png')
        info = prepare(source, temporary, boxes[image_id], args.mirror)
        with Image.open(temporary) as image:
            image.convert('RGB').save(target, format='JPEG', quality=95)
        temporary.unlink()
        records.append({'image_id':image_id,'path':relative,**info})
    (output/'crop_manifest.json').write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'images':len(records),'output':str(output)}, ensure_ascii=False))

if __name__ == '__main__':
    main()
