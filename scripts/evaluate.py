from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bootstrap
from bootstrap import ROOT,WORK
from pathlib import Path
from collections import defaultdict,Counter
import argparse,hashlib,json,csv,time,sqlite3
import numpy as np
from search_engine import load_database,rank_vector,GROUPS,DB

def metrics(label,results,relevant):
    if len(results)!=5 or relevant<=0:
        raise ValueError('Cần đúng 5 kết quả và ít nhất một ảnh liên quan trong gallery.')
    hits=np.array([int(r['label']==label) for r in results]);p=np.cumsum(hits)/np.arange(1,6)
    return {'P1':float(hits[0]),'P5':float(hits.mean()),'R5':float(hits.sum()/relevant),'AP5':float((p*hits).sum()/min(5,relevant))}

def main():
    parser=argparse.ArgumentParser(description='Đánh giá Top 5 bằng vector đã lưu, giữ riêng một query mỗi loài (seed mặc định 42).')
    parser.add_argument('--seed',type=int,default=42)
    parser.add_argument('--output',type=Path,default=WORK,help='Thư mục ghi JSON, CSV và bảng tổng hợp')
    args=parser.parse_args()
    output=args.output.resolve();output.mkdir(parents=True,exist_ok=True)
    rows,X=load_database();groups=defaultdict(list)
    for i,r in enumerate(rows):groups[r[2]].append(i)
    rng=np.random.default_rng(args.seed)
    unseen_labels=set()
    query_indices=[];excluded=set();unseen_indices=[]
    for label,indices in sorted(groups.items()):
        if label in unseen_labels:
            excluded.update(rows[i][0] for i in indices);unseen_indices.append(indices[0]);continue
        if len(indices)>=2:
            i=int(rng.choice(indices));query_indices.append(i);excluded.add(rows[i][0])
    gallery_i=[i for i,r in enumerate(rows) if r[0] not in excluded]
    grows=[rows[i] for i in gallery_i];G=X[gallery_i];counts=Counter(r[2] for r in grows)
    if not query_indices or len(grows)<5:
        raise ValueError('Không đủ dữ liệu để đánh giá Top 5 với query giữ riêng.')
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
    ev=output/'evidence';ev.mkdir(exist_ok=True)
    for key,r in chosen.items():(ev/(key+'.json')).write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
    energies={name:float(np.mean(np.sum(X[:,a:b]**2,axis=1))) for name,a,b in GROUPS}
    with sqlite3.connect(DB) as con:
        total_images=con.execute('SELECT COUNT(*) FROM Images').fetchone()[0]
        rejected=con.execute("SELECT COUNT(*) FROM Images WHERE Status='rejected'").fetchone()[0]
    summary={'seed':args.seed,'total_images':total_images,'rejected_images':rejected,'valid_images':len(rows),'valid_classes':len(groups),'gallery_size':len(grows),'gallery_classes':len(counts),'seen_queries':len(records),'unseen_labels':[],'unseen_images_withheld':0,'excluded_image_ids':sorted(excluded),'means':means,'search_median_ms':float(np.median(timing)*1000),'search_p95_ms':float(np.percentile(timing,95)*1000),'feature_matrix_bytes':int(X.nbytes),'feature_matrix_sha256':hashlib.sha256(X.astype('<f8').tobytes()).hexdigest(),'mean_group_squared_norm':energies,'cases':{key:{'file':Path(r['query_path']).name,'label':r['label'],'P5':r.get('P5')} for key,r in chosen.items()},'selection':'good=max P@5; mixed=nearest 0.4; hard=min P@5; external unseen species is evaluated separately','protocol':'One cached query vector per eligible class; all query IDs excluded from gallery; same-class labels define relevance; macro means; AP denominator=min(5,relevant).','correct_at_1':int(sum(r['P1'] for r in records)),'correct_in_top5':int(sum(round(r['P5']*5) for r in records)),'zero_hit_queries':sum(r['P5']==0 for r in records)}
    (output/'evaluation_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    with (output/'per_query_metrics.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['query_id','query_path','label','relevant_in_gallery','P1','P5','R5','AP5','search_seconds']);writer.writeheader()
        writer.writerows({k:r[k] for k in writer.fieldnames} for r in records)
    (output/'evaluation_all.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
    aggregate=[('P@1','P1'),('P@5','P5'),('R@5','R5'),('mAP@5','AP5')]
    with (output/'quantitative_summary.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f);writer.writerow(['metric','value','percent'])
        writer.writerows((name,means[key],f'{means[key]*100:.2f}') for name,key in aggregate)
    text_lines=[
        '# Kết quả đánh giá tổng hợp', '',
        f'{total_images} ảnh quản lý; {len(rows)} vector hợp lệ; {rejected} ảnh bị từ chối.',
        f'{len(records)} query / {len(grows)} ảnh gallery / seed {args.seed}.',
        'Mỗi loài lấy một query có vector sẵn; loại toàn bộ query khỏi gallery.',
        'Ảnh liên quan được xác định bằng cùng nhãn thư mục; lấy trung bình theo query.',
        'AP@5 chia cho min(5, số ảnh liên quan trong gallery).', '',
        '| Chỉ số | Kết quả |', '| --- | ---: |',
        *[f'| {name} | {means[key]*100:.2f}% |' for name,key in aggregate], '',
        f'Đúng hạng 1: {summary["correct_at_1"]}/{len(records)}; tổng ảnh cùng nhãn trong Top 5: {summary["correct_in_top5"]}/{len(records)*5}.',
        f'Query không có ảnh cùng nhãn trong Top 5: {summary["zero_hit_queries"]}.', '',
        'Đây là phép so khớp vector đã lưu; chưa bao gồm thời gian chuẩn hóa và trích xuất ảnh tải mới.',
        'Điểm cosine không phải xác suất cùng loài. Đánh giá nhãn loài chỉ là chỉ báo thay thế cho tương đồng thị giác.',
        'Các ca tốt/trung gian/khó được chọn sau đánh giá để minh họa, không phải ba query dùng tính trung bình.',
    ]
    (output/'quantitative_summary.md').write_text('\n'.join(text_lines)+'\n',encoding='utf-8')
    print(f'KẾT QUẢ ĐÁNH GIÁ TỔNG HỢP\nẢnh quản lý: {total_images}; vector hợp lệ: {len(rows)}; bị từ chối: {rejected}')
    print(f'Query: {len(records)} | Gallery: {len(grows)} | Seed: {args.seed}')
    for name,key in aggregate:print(f'{name:<6} = {means[key]*100:.2f}%')
    print(f'Đúng hạng 1: {summary["correct_at_1"]}/{len(records)}; đúng trong Top 5: {summary["correct_in_top5"]}/{len(records)*5}')
    print(f'Đã ghi kết quả: {output}')

if __name__=='__main__':main()
