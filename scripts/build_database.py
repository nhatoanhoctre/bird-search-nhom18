"""Build the feature database using the user's unchanged 1460-D extractor."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bootstrap
from bootstrap import ROOT, WORK
from config import DATABASE,DATASET,RUNTIME
from pathlib import Path
import hashlib, json, sqlite3, time, warnings, platform
from concurrent.futures import ProcessPoolExecutor, as_completed
import numpy as np

HERE = Path(__file__).resolve().parent
DB = DATABASE
CACHE = RUNTIME / 'feature_cache'
SOURCE = DATASET

def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def initialize_worker(cache_directory):
    # Windows starts a fresh interpreter for each worker; propagate the CLI path.
    global CACHE
    CACHE = Path(cache_directory)

def extract_one(path):
    import cv2
    cv2.setNumThreads(1)
    from feature_extractors import extract_raw_features
    p = Path(path)
    t = time.perf_counter()
    record = {'path': p.relative_to(ROOT).as_posix(), 'label': p.parent.name, 'sha256': digest(p)}
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            v = extract_raw_features(str(p))
        if v is None or v.shape != (1460,) or not np.isfinite(v).all() or np.linalg.norm(v) <= 0:
            raise ValueError('Invalid 1460-dimensional feature vector')
        record.update(status='ok', norm=float(np.linalg.norm(v)), warnings=list(dict.fromkeys(str(w.message) for w in caught)))
        np.save(CACHE / (p.stem + '.npy'), v.astype('<f8'))
    except Exception as exc:
        record.update(status='rejected', error=str(exc))
    record['seconds'] = time.perf_counter() - t
    (CACHE / (p.stem + '.json')).write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
    return record

SCHEMA = '''
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS FeatureConfigs (
 ConfigID INTEGER PRIMARY KEY, Name TEXT NOT NULL, Dimension INTEGER NOT NULL CHECK(Dimension=1460),
 ExtractorSHA256 TEXT NOT NULL, PreprocessSHA256 TEXT NOT NULL, ParametersJSON TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS Images (
 ImageID INTEGER PRIMARY KEY, ImagePath TEXT NOT NULL UNIQUE, SpeciesLabel TEXT NOT NULL,
 SHA256 TEXT NOT NULL, Width INTEGER NOT NULL CHECK(Width=300), Height INTEGER NOT NULL CHECK(Height=300),
 Status TEXT NOT NULL CHECK(Status IN ('ok','rejected')), Error TEXT);
CREATE TABLE IF NOT EXISTS Features (
 ImageID INTEGER NOT NULL REFERENCES Images(ImageID), ConfigID INTEGER NOT NULL REFERENCES FeatureConfigs(ConfigID),
 Vector BLOB NOT NULL CHECK(length(Vector)=11680), DType TEXT NOT NULL CHECK(DType='<f8'),
 L2Norm REAL NOT NULL, ExtractionSeconds REAL NOT NULL, WarningsJSON TEXT NOT NULL,
 PRIMARY KEY(ImageID,ConfigID));
CREATE TABLE IF NOT EXISTS QueryRuns (
 QueryID INTEGER PRIMARY KEY, CreatedAt TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 QueryPath TEXT NOT NULL, QuerySHA256 TEXT NOT NULL, ConfigID INTEGER NOT NULL REFERENCES FeatureConfigs(ConfigID),
 ExtractionSeconds REAL NOT NULL, SearchSeconds REAL NOT NULL);
CREATE TABLE IF NOT EXISTS QueryResults (
 QueryID INTEGER NOT NULL REFERENCES QueryRuns(QueryID), Rank INTEGER NOT NULL CHECK(Rank BETWEEN 1 AND 5),
 ImageID INTEGER NOT NULL REFERENCES Images(ImageID), Similarity REAL NOT NULL, Distance REAL NOT NULL,
 PRIMARY KEY(QueryID,Rank), UNIQUE(QueryID,ImageID));
'''

def main():
    global DB,CACHE,SOURCE,WORK
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database',type=Path,default=DB)
    parser.add_argument('--dataset',type=Path,default=SOURCE)
    parser.add_argument('--cache',type=Path,default=CACHE)
    parser.add_argument('--results',type=Path,default=WORK)
    parser.add_argument('--workers',type=int,default=12)
    args=parser.parse_args()
    if args.workers<1:parser.error('--workers must be positive')
    DB=args.database.resolve();CACHE=args.cache.resolve();SOURCE=args.dataset.resolve();WORK=args.results.resolve()
    WORK.mkdir(parents=True,exist_ok=True)
    import cv2, scipy, skimage
    CACHE.mkdir(parents=True, exist_ok=True); DB.parent.mkdir(parents=True, exist_ok=True)
    fingerprint={'extractor_sha256':digest(ROOT/'feature_extractors.py'),'preprocess_sha256':digest(ROOT/'bird_preprocess.py'),'python':platform.python_version(),'numpy':np.__version__,'opencv':cv2.__version__,'scipy':scipy.__version__,'scikit_image':skimage.__version__}
    fingerprint_path=CACHE/'.configuration.json'
    if fingerprint_path.exists():
        if json.loads(fingerprint_path.read_text(encoding='utf-8'))!=fingerprint:raise RuntimeError('Checkpoint belongs to another code or library configuration; choose a new cache directory.')
    else:
        if list(CACHE.glob('*.json')):raise RuntimeError('Existing cache has no configuration fingerprint; verify provenance before reuse.')
        fingerprint_path.write_text(json.dumps(fingerprint,indent=2),encoding='utf-8')
    files = sorted(SOURCE.glob('*/*.jpg'))
    if not files:raise ValueError('No JPEG images found in dataset.')
    if DB.exists(): raise RuntimeError('Database already exists; preserve it and choose a new build destination.')
    start = time.perf_counter(); records = {}; todo = []
    for p in files:
        cached = CACHE / (p.stem + '.json')
        if cached.exists():
            r = json.loads(cached.read_text(encoding='utf-8'))
            if r['sha256'] == digest(p): records[str(p)] = r; continue
        todo.append(str(p))
    print(f'INPUT={len(files)} CLASSES={len({p.parent.name for p in files})} RESUME={len(records)}', flush=True)
    with ProcessPoolExecutor(max_workers=args.workers, initializer=initialize_worker, initargs=(CACHE,)) as pool:
        futures = {pool.submit(extract_one, p): p for p in todo}
        for i, future in enumerate(as_completed(futures), 1):
            records[futures[future]] = future.result()
            if i % 20 == 0 or i == len(todo):
                print(f'EXTRACTED {i}/{len(todo)} elapsed={time.perf_counter()-start:.1f}s', flush=True)
    with sqlite3.connect(DB) as con:
        con.executescript(SCHEMA)
        params = {'image_size':300,'groups':[210,179,527,544],'normalization':'L2 of concatenated vector','similarity':'cosine','PCA':False,'FAISS':False,'versions':{'python':platform.python_version(),'numpy':np.__version__,'opencv':cv2.__version__,'scipy':scipy.__version__,'scikit_image':skimage.__version__}}
        con.execute('INSERT INTO FeatureConfigs VALUES (1,?,?,?,?,?)', ('chapter2_1460_L2',1460,digest(ROOT/'feature_extractors.py'),digest(ROOT/'bird_preprocess.py'),json.dumps(params)))
        for image_id,p in enumerate(files,1):
            r=records[str(p)]
            con.execute('INSERT INTO Images VALUES (?,?,?,?,?,?,?,?)',(image_id,r['path'],r['label'],r['sha256'],300,300,r['status'],r.get('error')))
            if r['status']=='ok':
                v=np.load(CACHE/(p.stem+'.npy'))
                con.execute('INSERT INTO Features VALUES (?,?,?,?,?,?,?)',(image_id,1,v.astype('<f8').tobytes(),'<f8',r['norm'],r['seconds'],json.dumps(r['warnings'],ensure_ascii=False)))
        assert con.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        assert not con.execute('PRAGMA foreign_key_check').fetchall()
        summary={'input':len(files),'success':sum(r['status']=='ok' for r in records.values()),'rejected':[r for r in records.values() if r['status']!='ok'],'elapsed_wall_seconds':time.perf_counter()-start,'sum_extraction_seconds':sum(r['seconds'] for r in records.values()),'configuration':params,'database':DB.relative_to(ROOT).as_posix() if DB.is_relative_to(ROOT) else str(DB),'extractor_sha256':digest(ROOT/'feature_extractors.py'),'reused_checkpoints':len(files)-len(todo),'computed_this_run':len(todo)}
    summary['database_bytes']=DB.stat().st_size
    (DB.parent/'schema.sql').write_text(SCHEMA,encoding='utf-8')
    (WORK/'build_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2),flush=True)

if __name__=='__main__': main()
