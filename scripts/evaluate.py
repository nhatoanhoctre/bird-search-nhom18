from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bootstrap
from bootstrap import ROOT,WORK
from pathlib import Path
from collections import defaultdict,Counter
import json,csv,time,sqlite3
import numpy as np
from search_engine import load_database,rank_vector,GROUPS,DB

def metrics(label,results,relevant):
    hits=np.array([int(r['label']==label) for r in results]);p=np.cumsum(hits)/np.arange(1,6)
    return {'P1':float(hits[0]),'P5':float(hits.mean()),'R5':float(hits.sum()/relevant),'AP5':float((p*hits).sum()/min(5,relevant))}

def main():
    rows,X=load_database();groups=defaultdict(list)
    for i,r in enumerate(rows):groups[r[2]].append(i)
    rng=np.random.default_rng(42)
    unseen_labels=set()
    query_indices=[];excluded=set();unseen_indices=[]
    for label,indices in sorted(groups.items()):
        if label in unseen_labels:
            excluded.update(rows[i][0] for i in indices);unseen_indices.append(indices[0]);continue
        if len(indices)>=2:
            i=int(rng.choice(indices));query_indices.append(i);excluded.add(rows[i][0])
    gallery_i=[i for i,r in enumerate(rows) if r[0] not in excluded]
    grows=[rows[i] for i in gallery_i];G=X[gallery_i];counts=Counter(r[2] for r in grows)
    records=[]
    for i in query_indices:
        t=time.perf_counter();results=rank_vector(X[i],G,grows);elapsed=time.perf_counter()-t
        r={'query_path':rows[i][1],'query_id':rows[i][0],'label':rows[i][2],'results':results,'search_seconds':elapsed,'relevant_in_gallery':counts[rows[i][2]],**metrics(rows[i][2],results,counts[rows[i][2]])}
        assert rows[i][0] not in {x['image_id'] for x in results}
        records.append(r)
    means={k:float(np.mean([r[k] for r in records])) for k in ['P1','P5','R5','AP5']}
    timing=[]
    for _ in range(30):
        t=time.perf_counter();rank_vector(X[query_indices[0]],G,grows);timing.append(time.perf_counter()-t)
    chosen={
        'good':max(records,key=lambda r:(r['P5'],r['P1'],r['AP5'])),
        'mixed':min(records,key=lambda r:abs(r['P5']-.4)),
        'hard':min(records,key=lambda r:(r['P5'],r['P1'],r['AP5'])),
    }
    for key,r in chosen.items():
        i=next(i for i,x in enumerate(rows) if x[0]==r['query_id']);r=dict(r)
        r.update(case=key,dimension=1460,norm=float(np.linalg.norm(X[i])),gallery_size=len(grows),first_values=X[i,:12].tolist(),protocol='held_out_cached_vector')
        chosen[key]=r
    ev=WORK/'evidence';ev.mkdir(exist_ok=True)
    for key,r in chosen.items():(ev/(key+'.json')).write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
    energies={name:float(np.mean(np.sum(X[:,a:b]**2,axis=1))) for name,a,b in GROUPS}
    summary={'seed':42,'valid_images':len(rows),'valid_classes':len(groups),'gallery_size':len(grows),'gallery_classes':len(counts),'seen_queries':len(records),'unseen_labels':[],'unseen_images_withheld':0,'excluded_image_ids':sorted(excluded),'means':means,'search_median_ms':float(np.median(timing)*1000),'search_p95_ms':float(np.percentile(timing,95)*1000),'feature_matrix_bytes':int(X.nbytes),'mean_group_squared_norm':energies,'cases':{key:{'file':Path(r['query_path']).name,'label':r['label'],'P5':r.get('P5')} for key,r in chosen.items()},'selection':'good=max P@5; mixed=nearest 0.4; hard=min P@5; external unseen species is evaluated separately'}
    (WORK/'evaluation_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    with (WORK/'per_query_metrics.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['query_id','query_path','label','relevant_in_gallery','P1','P5','R5','AP5','search_seconds']);writer.writeheader()
        writer.writerows({k:r[k] for k in writer.fieldnames} for r in records)
    (WORK/'evaluation_all.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
