"""Export every selected dataset image as a transparent PNG and a comparison preview."""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent


def export_one(job):
    source, output_root, seeds, recompute = job
    import cv2
    import numpy as np
    import bird_preprocess as bp

    cv2.setNumThreads(1)
    source, output_root = Path(source), Path(output_root)
    relative = source.relative_to(ROOT / 'dataset')
    record = {'source': relative.as_posix(), 'source_sha256': bp.sha256(source)}
    try:
        image = bp.read_image(source)
        if seeds:
            labels = np.full(image.shape[:2], cv2.GC_PR_FGD, np.uint8)
            labels[[0, -1], :] = cv2.GC_BGD
            labels[:, [0, -1]] = cv2.GC_BGD
            for key, value in [('background', cv2.GC_BGD), ('foreground', cv2.GC_FGD)]:
                for x1, y1, x2, y2 in seeds.get(key, []):
                    if not (0 <= x1 < x2 <= 300 and 0 <= y1 < y2 <= 300):
                        raise ValueError('Seed rectangle must be inside the 300x300 image')
                    labels[y1:y2, x1:x2] = value
            cv2.setRNGSeed(42)
            cv2.grabCut(image, labels, None, np.zeros((1, 65)), np.zeros((1, 65)),
                        5, cv2.GC_INIT_WITH_MASK)
            mask = bp.binary_mask(labels)
            flags, ratio, components = bp.mask_flags(mask)
            info = {'flags': flags, 'foreground_ratio': ratio, 'components_ge30px': components}
            method = 'grabcut_with_explicit_foreground_seeds'
        else:
            cached = None
            if not recompute:
                try:
                    cached = bp.load_cached_mask(source, ROOT / 'dataset', ROOT / 'preprocess_output')
                except ValueError:
                    pass
            if cached is not None:
                mask, info = cached
                method = 'validated_existing_mask'
            else:
                mask, _, info = bp.segment(image, compare=True)
                method = 'grabcut_recomputed'
        if not mask.any():
            raise ValueError('Empty foreground; add explicit seeds to scripts/background_seeds.json')
        rgba = cv2.cvtColor(image, cv2.COLOR_BGR2BGRA)
        rgba[:, :, 3] = mask
        paths = {kind: output_root / kind / relative.with_suffix(ext) for kind, ext in
                 [('foreground', '.png'), ('masks', '.png'), ('previews', '.jpg')]}
        bp.write_image(paths['foreground'], rgba)
        bp.write_image(paths['masks'], mask)
        bp.write_image(paths['previews'], bp.preview(image, mask))
        # Verify the files actually written, including alpha and unchanged source pixels.
        actual = cv2.imdecode(np.fromfile(str(paths['foreground']), np.uint8), cv2.IMREAD_UNCHANGED)
        if actual is None or actual.shape != (300, 300, 4):
            raise ValueError('Invalid exported PNG')
        if not np.array_equal(actual[:, :, 3], mask) or not np.array_equal(actual[:, :, :3], image):
            raise ValueError('Exported pixels or alpha differ from source and mask')
        if bp.sha256(source) != record['source_sha256']:
            raise ValueError('Source changed during export')
        record.update(status='ok', method=method, version=bp.VERSION,
                      foreground_ratio=float((mask > 0).mean()), flags=info.get('flags', []),
                      reviewed=False, seeds=seeds,
                      files={kind: p.relative_to(output_root).as_posix() for kind, p in paths.items()},
                      output_sha256=bp.sha256(paths['foreground']))
    except Exception as exc:
        record.update(status='failed', error=f'{type(exc).__name__}: {exc}')
    return record


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'data' / 'background_removed')
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--recompute', action='store_true', help='Run GrabCut instead of using cached masks')
    args = parser.parse_args()
    if args.workers < 1:
        parser.error('--workers must be positive')
    output = args.output.resolve()
    protected = [ROOT / 'dataset', ROOT / 'preprocess_output', ROOT / 'database',
                 ROOT / 'data' / 'raw', ROOT / 'data' / 'cropped', ROOT / 'data' / 'result_grabcut']
    if output == ROOT or any(output == p or output.is_relative_to(p) or p.is_relative_to(output) for p in protected):
        parser.error('Choose a separate export folder outside the source data and existing masks')
    files = sorted((ROOT / 'dataset').glob('*/*.jpg'))
    if not files:
        parser.error('No dataset images found')
    seeds_path = ROOT / 'scripts' / 'background_seeds.json'
    seeds = json.loads(seeds_path.read_text(encoding='utf-8')) if seeds_path.exists() else {}
    output.mkdir(parents=True, exist_ok=True)
    jobs = [(str(p), str(output), seeds.get(p.relative_to(ROOT / 'dataset').as_posix()), args.recompute)
            for p in files]
    records = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for i, record in enumerate(pool.map(export_one, jobs), 1):
            records.append(record)
            if i % 100 == 0 or i == len(files):
                print(f'{i}/{len(files)} images processed', flush=True)
    failed = [r for r in records if r['status'] != 'ok']
    summary = {'input': len(files), 'species': len({p.parent.name for p in files}),
               'success': len(files) - len(failed), 'failed': len(failed),
               'methods': dict(Counter(r.get('method', 'failed') for r in records)),
               'flagged': sum(bool(r.get('flags')) for r in records),
               'quality_note': 'GrabCut outputs require visual review; flags are heuristics, not accuracy scores.'}
    (output / 'manifest.json').write_text(json.dumps({'summary': summary, 'images': records},
                                                   ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    for record in failed:
        print(record['source'], record['error'])
    return 1 if failed else 0


if __name__ == '__main__':
    raise SystemExit(main())
