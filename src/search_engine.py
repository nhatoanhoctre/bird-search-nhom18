from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bootstrap
from bootstrap import ROOT
from pathlib import Path
import sqlite3, hashlib, json, time
import numpy as np
from feature_extractors import extract_raw_features
from config import DATABASE,relative_path

DB=DATABASE
GROUPS=[('Màu sắc',0,210),('Kết cấu',210,389),('Hình dạng',389,916),('Không gian',916,1460)]

def load_database():
    with sqlite3.connect(DB) as con:
        con.execute('PRAGMA foreign_keys=ON')
        config=con.execute('SELECT ExtractorSHA256,PreprocessSHA256 FROM FeatureConfigs WHERE ConfigID=1').fetchone()
        if config != tuple(hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['feature_extractors.py','bird_preprocess.py']):
            raise ValueError('Mã trích xuất đã thay đổi; cần xây dựng lại CSDL cho cùng cấu hình.')
        rows=con.execute('SELECT i.ImageID,i.ImagePath,i.SpeciesLabel,f.Vector FROM Images i JOIN Features f USING(ImageID) WHERE f.ConfigID=1 ORDER BY i.ImageID').fetchall()
    matrix=np.stack([np.frombuffer(r[3],dtype='<f8') for r in rows])
    if matrix.shape[1]!=1460 or not np.isfinite(matrix).all() or not np.allclose(np.linalg.norm(matrix,axis=1),1,atol=1e-10):
        raise ValueError('CSDL đặc trưng không hợp lệ.')
    return rows,matrix

def rank_vector(q,matrix,rows,exclude_ids=()):
    q=np.asarray(q,dtype=np.float64)
    if q.shape!=(1460,) or not np.isfinite(q).all() or np.linalg.norm(q)==0:raise ValueError('Vector truy vấn không hợp lệ.')
    q=q/np.linalg.norm(q)
    scores=np.clip(matrix@q,-1,1)
    allowed=[i for i,r in enumerate(rows) if r[0] not in exclude_ids]
    order=sorted(allowed,key=lambda i:(-scores[i],rows[i][0]))[:5]
    results=[]
    for rank,i in enumerate(order,1):
        r=rows[i];v=matrix[i]
        contributions={name:float(q[a:b]@v[a:b]) for name,a,b in GROUPS}
        results.append({'rank':rank,'image_id':r[0],'path':r[1],'label':r[2],'similarity':float(scores[i]),'distance':float(1-scores[i]),'contributions':contributions})
    return results

def query(path,exclude_ids=(),persist=True):
    rows,matrix=load_database()
    if exclude_ids:
        excluded=set(exclude_ids);keep=[i for i,r in enumerate(rows) if r[0] not in excluded]
        rows=[rows[i] for i in keep];matrix=matrix[keep]
    t=time.perf_counter();q=extract_raw_features(str(path));extract_seconds=time.perf_counter()-t
    t=time.perf_counter();results=rank_vector(q,matrix,rows);search_seconds=time.perf_counter()-t
    out={'query_path':relative_path(path),'query_sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest(),'dimension':1460,'norm':float(np.linalg.norm(q)),'first_values':q[:12].tolist(),'extract_seconds':extract_seconds,'search_seconds':search_seconds,'gallery_size':len(rows),'results':results}
    if persist:
        with sqlite3.connect(DB) as con:
            con.execute('PRAGMA foreign_keys=ON')
            cur=con.execute('INSERT INTO QueryRuns(QueryPath,QuerySHA256,ConfigID,ExtractionSeconds,SearchSeconds) VALUES (?,?,1,?,?)',(out['query_path'],out['query_sha256'],extract_seconds,search_seconds))
            out['query_id']=cur.lastrowid
            con.executemany('INSERT INTO QueryResults VALUES (?,?,?,?,?)',[(out['query_id'],r['rank'],r['image_id'],r['similarity'],r['distance']) for r in results])
    return out

