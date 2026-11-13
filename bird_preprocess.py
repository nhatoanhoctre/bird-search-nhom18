"""GrabCut for curated 300x300 birds. Never writes source images.
Automatic flags are heuristics, NOT confidence scores or segmentation accuracy.
"""
from pathlib import Path
import hashlib
import json
import cv2
import numpy as np

VERSION = 'grabcut-300-v1'
SIZE = (300, 300)


def read_image(path):
    # imdecode supports Vietnamese/Unicode paths on Windows.
    image = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f'Cannot decode image: {path}')
    if image.shape[:2] != SIZE:
        raise ValueError(f'Expected 300x300, got {image.shape[1]}x{image.shape[0]}: {path}')
    return image


def write_image(path, image):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    params = [cv2.IMWRITE_JPEG_QUALITY, 82] if path.suffix.lower() in {".jpg", ".jpeg"} else []
    ok, encoded = cv2.imencode(path.suffix, image, params)
    if not ok:
        raise ValueError(f'Cannot encode: {path}')
    encoded.tofile(str(path))


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def binary_mask(labels):
    return np.where((labels == cv2.GC_FGD) | (labels == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)


def _run(image, margin, iterations):
    cv2.setRNGSeed(42)
    h, w = image.shape[:2]
    labels = np.zeros((h, w), np.uint8)
    bg, fg = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(image, labels, (margin, margin, w-2*margin, h-2*margin), bg, fg,
                iterations, cv2.GC_INIT_WITH_RECT)
    return labels


def mask_flags(mask):
    a = mask > 0
    ratio = float(a.mean())
    flags = []
    if ratio == 0:
        flags.append('empty_mask')
    elif ratio < .025:
        flags.append('small_foreground')
    if ratio > .70:
        flags.append('large_foreground')
    if a[:3].any() or a[-3:].any() or a[:, :3].any() or a[:, -3:].any():
        flags.append('near_image_edge')
    n, _, stats, _ = cv2.connectedComponentsWithStats(a.astype(np.uint8), 8)
    significant = sum(int(s[cv2.CC_STAT_AREA]) >= 30 for s in stats[1:])
    if significant > 3:
        flags.append('fragmented_mask')
    return flags, ratio, int(significant)


def segment(image, compare=True):
    if image.shape[:2] != SIZE:
        raise ValueError('GrabCut input must be 300x300. No automatic resizing.')
    # Only 1-pixel border is definite background; less clipping than repo's 10px.
    # Still requires manual seeds for a bird touching the outermost image edge.
    labels = _run(image, margin=1, iterations=5)
    mask = binary_mask(labels)
    flags, ratio, components = mask_flags(mask)
    iou = None
    if compare:
        try:
            alternative = binary_mask(_run(image, margin=8, iterations=3)) > 0
            primary = mask > 0
            union = np.logical_or(primary, alternative).sum()
            iou = float(np.logical_and(primary, alternative).sum()/union) if union else 0.0
            if iou < .85:
                flags.append('sensitive_to_configuration')
        except cv2.error:
            flags.append('comparison_failed')
    # No opening: protects thin legs/beaks; no silent Otsu/all-white fallback.
    return mask, labels, {'version': VERSION, 'flags': flags,
        'foreground_ratio': ratio, 'components_ge30px': components,
        'configuration_iou': iou, 'reviewed': False, 'status': 'failed_empty_mask' if not mask.any() else 'needs_visual_review'}


def sidecar_paths(image_path, input_root, output_root):
    rel = Path(image_path).resolve().relative_to(Path(input_root).resolve())
    base = Path(output_root)
    return {kind: base/kind/Path(str(rel)+ext) for kind, ext in
            [('masks','.png'), ('labels','.png'), ('metadata','.json'), ('previews','.jpg')]}


def preview(image, mask):
    cut = np.full_like(image, 235)
    cut[mask > 0] = image[mask > 0]
    panels = [image.copy(), cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR), cut]
    out = np.full((330,900,3),255,np.uint8)
    for j,(panel,title) in enumerate(zip(panels,['ORIGINAL 300x300','MASK (not ground truth)','FOREGROUND PREVIEW'])):
        out[30:,j*300:(j+1)*300] = panel
        cv2.putText(out,title,(j*300+6,20),cv2.FONT_HERSHEY_SIMPLEX,.43,(0,0,0),1,cv2.LINE_AA)
    return out


def save_result(image_path, image, mask, labels, info, input_root, output_root):
    src = Path(image_path).resolve()
    paths = sidecar_paths(src,input_root,output_root)
    if Path(output_root).resolve() == Path(input_root).resolve() or Path(output_root).resolve().is_relative_to(Path(input_root).resolve()):
        raise ValueError('Output must be outside the input image folder.')
    if any(p.resolve() == src for p in paths.values()):
        raise ValueError('Refusing to overwrite source image')
    info = dict(info, source_sha256=sha256(src), source_relative=str(src.relative_to(Path(input_root).resolve())),
                width=300,height=300)
    for key,data in [('masks',mask),('labels',labels),('previews',preview(image,mask))]:
        write_image(paths[key],data)
    paths['metadata'].parent.mkdir(parents=True,exist_ok=True)
    paths['metadata'].write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf-8')
    return info


def load_cached_mask(image_path, input_root, output_root):
    paths = sidecar_paths(image_path,input_root,output_root)
    if not paths['metadata'].exists():
        return None
    info = json.loads(paths['metadata'].read_text(encoding='utf-8'))
    if info.get('source_sha256') != sha256(image_path) or info.get('version') != VERSION:
        raise ValueError('Stale mask: rerun preprocessing for this image')
    mask = cv2.imdecode(np.fromfile(str(paths['masks']),dtype=np.uint8),cv2.IMREAD_GRAYSCALE)
    if mask is None or mask.shape != SIZE or not np.isin(mask,[0,255]).all() or not mask.any():
        raise ValueError('Missing, invalid or empty mask; review it before feature extraction')
    return mask, info
