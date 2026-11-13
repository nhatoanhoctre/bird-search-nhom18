from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bootstrap
from bootstrap import ROOT,WORK
from pathlib import Path
import sqlite3,json,time,uuid
import numpy as np
from PIL import Image
from flask import Flask,request,send_file,render_template_string,url_for
from markupsafe import escape
from search_engine import DB,query,load_database
from prepare_query import prepare,prepare_for_search
from config import RUNTIME,relative_path
app=Flask(__name__);app.config['MAX_CONTENT_LENGTH']=10*1024*1024
app.config.update(UPLOAD_DIR=RUNTIME/'uploads',PREPARED_DIR=RUNTIME/'prepared',EVIDENCE_DIR=WORK/'evidence')
CSS='''body{font:16px Segoe UI,Arial;background:#f4f6f8;color:#192632;margin:0}main{max-width:1240px;margin:24px auto;background:white;padding:26px 32px;border:1px solid #dce2e8}h1{font-size:26px;margin:0 0 6px}h2{font-size:20px;margin-top:25px}p{line-height:1.5}nav{background:#153b56;padding:16px 35px;color:white}nav a{color:white;margin-right:25px;text-decoration:none}.meta{color:#536674;font-size:14px}.stats,.results{display:flex;gap:14px;margin:18px 0}.stat{background:#f0f4f7;padding:13px 18px;flex:1}.stat b{font-size:24px;display:block}.card{flex:1;min-width:0;border:1px solid #ccd6de;padding:10px}.card img{width:100%;aspect-ratio:1;object-fit:contain}.name{font-size:12px;overflow-wrap:anywhere}.score{font-size:19px;font-weight:600;color:#174d6e}table{border-collapse:collapse;width:100%;font-size:14px}td,th{border:1px solid #899ba8;padding:8px;text-align:left}th{background:#f1f5f8}button,.button{display:inline-block;background:#175278;color:white;border:0;padding:11px 17px;text-decoration:none;cursor:pointer}input{padding:9px}.query{display:flex;gap:20px}.query img{width:200px;height:200px;object-fit:contain;border:1px solid #ccd6de}code{font-size:13px} .warn{color:#8a3c16}'''
CSS+='''fieldset{border:1px solid #ccd6de;margin:20px 0;padding:16px}legend{font-weight:600}.coordinates{display:flex;gap:16px;flex-wrap:wrap}.coordinates label{display:flex;flex-direction:column;gap:6px}.coordinates input{width:110px}.preview{display:flex;gap:28px;flex-wrap:wrap;margin:20px 0}.preview img{width:300px;height:300px;object-fit:contain;border:1px solid #ccd6de}.actions{display:flex;gap:14px;align-items:center;flex-wrap:wrap;margin:20px 0}'''
FRAME='''<!doctype html><html lang="vi"><meta charset="utf-8"><title>Nhóm 18 · Tìm kiếm ảnh chim</title><style>{{css}}</style><nav><b>NHÓM 18</b> &nbsp; Hệ CSDL ảnh chim &nbsp; | &nbsp; <a href="/">Truy vấn</a><a href="/prepare">Chuẩn hóa ảnh</a><a href="/database">Cơ sở dữ liệu</a></nav><main>{{body|safe}}</main></html>'''
def page(body):return render_template_string(FRAME,css=CSS,body=body)
@app.get('/health')
def health():
    import hashlib
    return {'project':'bird-search-nhom18','folder_id':hashlib.sha256(str(ROOT).encode('utf-8')).hexdigest()[:20]}
def save_image_upload(file,directory):
    if file is None or not file.filename:raise ValueError('Hãy chọn một tệp ảnh.')
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    temporary=directory/(uuid.uuid4().hex+'.upload')
    try:
        file.save(temporary)
        with Image.open(temporary) as uploaded:
            image_format=uploaded.format;uploaded.verify()
        suffix={'JPEG':'.jpg','PNG':'.png','WEBP':'.webp','BMP':'.bmp','GIF':'.gif','TIFF':'.tiff','ICO':'.ico'}.get(image_format,'.image')
        destination=temporary.with_suffix(suffix);temporary.rename(destination)
        return destination
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
def result_view(data,title):
    html=f'<h1>{title}</h1><p class="meta">1.460 chiều · Chuẩn hóa L2 · Cosine · Top 5</p>'
    html+=f'<div class="query"><img src="{url_for("image",path=data["query_path"])}"><div><h2>Ảnh truy vấn</h2><p>{data.get("original_name",Path(data["query_path"]).name)}</p><p>Tập tìm kiếm: <b>{data["gallery_size"]} ảnh</b> · Chuẩn L2: <b>{data["norm"]:.6f}</b></p>'
    if 'P5' in data:html+=f'<p>Đối chiếu nhãn thư mục: P@5 = {data["P5"]:.0%}. Ảnh truy vấn đã được giữ riêng.</p>'
    if data.get('case')=='unseen':html+='<p class="warn">Loài của ảnh truy vấn không có trong tập tìm kiếm.</p>'
    if 'extract_seconds' in data:html+=f'<p>Trích xuất {data["extract_seconds"]:.3f} s · So khớp {1000*data["search_seconds"]:.3f} ms</p>'
    html+='</div></div><h2>5 ảnh tương đồng nhất</h2><div class="results">'
    for r in data['results']:
        src=url_for('image',path=r['path']);name=Path(r['path']).name
        html+=f'<div class="card"><img src="{src}"><p class="score">#{r["rank"]} · {100*r["similarity"]:.4f}%</p><p class="name">{name}</p></div>'
    html+='</div><h2>Giá trị so khớp và đóng góp vào tích vô hướng</h2><table><tr><th>Hạng</th><th>ImageID</th><th>Cosine</th><th>1 − cosine</th><th>Màu sắc</th><th>Kết cấu</th><th>Hình dạng</th><th>Không gian</th></tr>'
    for r in data['results']:
        html+=f'<tr><td>{r["rank"]}</td><td>{r["image_id"]}</td><td>{r["similarity"]:.8f}</td><td>{r["distance"]:.8f}</td>'+''.join(f'<td>{v:.8f}</td>' for v in r['contributions'].values())+'</tr>'
    return html+'</table><p class="meta">Điểm cosine mô tả độ gần của vector, không phải xác suất hai ảnh cùng loài.</p>'
@app.get('/')
def index():
    body='<h1>Tìm kiếm ảnh chim theo nội dung</h1><p>Chọn ảnh chim và tìm năm ảnh tương đồng nhất.</p><form action="/search" method="post" enctype="multipart/form-data"><input name="image" type="file" accept="image/*" required><button>Tìm 5 ảnh giống nhất</button></form><h2>Các truy vấn đã chạy</h2>'
    for key,title in [('good','Trường hợp tốt'),('mixed','Trường hợp trung gian'),('hard','Trường hợp khó'),('unseen','Loài ngoài tập tìm kiếm'),('live','Truy vấn tải ảnh mới')]:
        if (WORK/'evidence'/(key+'.json')).exists():body+=f'<p><a class="button" href="/case/{key}">{title}</a></p>'
    return page(body)
@app.route('/prepare',methods=['GET','POST'])
def prepare_image():
    form='''<h1>Chuẩn hóa ảnh chim</h1><p>Minh họa các bước cắt ảnh theo khung bao, đưa về 300 × 300 và lật ngang. Xem ảnh trước và sau để trình bày quá trình xử lý.</p><form action="/prepare" method="post" enctype="multipart/form-data"><label>Ảnh nguồn <input name="image" type="file" accept="image/*" required></label><fieldset><legend>Khung bao vùng chim</legend><p class="meta">Nhập đủ bốn giá trị theo pixel của ảnh gốc. Có thể bỏ trống nếu ảnh đã là 300 × 300.</p><div class="coordinates"><label>X<input name="x" type="number" min="0" step="any"></label><label>Y<input name="y" type="number" min="0" step="any"></label><label>Chiều rộng<input name="w" type="number" min="0" step="any"></label><label>Chiều cao<input name="h" type="number" min="0" step="any"></label></div></fieldset><p><label><input type="checkbox" name="mirror">Lật ngang để đầu chim hướng trái</label></p><button>Chuẩn hóa ảnh</button></form>'''
    if request.method=='GET':return page(form)
    try:
        file=request.files.get('image')
        fields=[request.form.get(k,'').strip() for k in ['x','y','w','h']]
        if any(fields) and not all(fields):raise ValueError('Cần nhập đủ x, y, chiều rộng và chiều cao của khung bao.')
        bbox=list(map(float,fields)) if all(fields) else None
        source=save_image_upload(file,app.config['PREPARED_DIR'])
        ident=source.stem;destination=source.with_suffix('.normalized.png')
        metadata=prepare(source,destination,bbox,request.form.get('mirror')=='on')
        metadata.update(original_name=file.filename,source_path=relative_path(source),prepared_path=relative_path(destination))
        destination.with_suffix('.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf-8')
        preview=render_template_string('''<h1>Ảnh đã được chuẩn hóa</h1><p>{{name}}</p><div class="preview"><div><h2>Ảnh gốc</h2><img src="{{source_url}}"></div><div><h2>Ảnh sau chuẩn hóa 300 × 300</h2><img src="{{prepared}}"></div></div><p>Lật ngang: {{mirrored}}</p><div class="actions"><a class="button" href="{{download}}">Tải ảnh đã chuẩn hóa</a><a class="button" href="/">Sang trang truy vấn</a><a href="/prepare">Chuẩn hóa ảnh khác</a></div><p class="meta">Trang này dùng để minh họa các bước xử lý. Bạn có thể truy vấn trực tiếp từ ảnh gốc.</p>''',name=file.filename,source_url=url_for('image',path=str(source)),prepared=url_for('image',path=str(destination)),mirrored='Có' if metadata['mirrored'] else 'Không',download=url_for('download_prepared',ident=ident))
        return page(preview)
    except Exception as exc:return page('<h1>Chưa thể chuẩn hóa ảnh</h1><p>'+str(escape(exc))+'</p><p><a href="/prepare">Quay lại chuẩn hóa ảnh</a></p>'),400
@app.get('/prepared/<ident>/download')
def download_prepared(ident):
    if len(ident)!=32 or any(c not in '0123456789abcdef' for c in ident):return 'Not found',404
    path=Path(app.config['PREPARED_DIR'])/(ident+'.normalized.png')
    if not path.is_file():return 'Not found',404
    return send_file(path,as_attachment=True,download_name='chim_da_chuan_hoa.png')
@app.get('/case/<key>')
def case(key):
    if key not in ['good','mixed','hard','unseen','live']:return 'Not found',404
    data=json.loads((WORK/'evidence'/(key+'.json')).read_text(encoding='utf-8'))
    return page(result_view(data,'Kết quả truy vấn ảnh chim'))
@app.get('/image')
def image():
    p=Path(request.args['path']);p=p if p.is_absolute() else ROOT/p;p=p.resolve()
    if not p.is_relative_to(ROOT) or p.suffix.lower() not in ['.jpg','.png','.jpeg','.webp','.bmp','.gif','.tiff','.ico']:return 'Invalid path',400
    return send_file(p)
@app.post('/search')
def upload():
    try:
        file=request.files.get('image')
        source=save_image_upload(file,app.config['UPLOAD_DIR'])
        dest=source.with_suffix('.normalized.png')
        preprocessing=prepare_for_search(source,dest)
        exclusions=app.config.get('QUERY_EXCLUDE_IDS',())
        data=query(dest,exclude_ids=exclusions);data['case']='live';data['original_name']=file.filename;data['original_path']=relative_path(source);data['preprocessing']=preprocessing
        evidence=Path(app.config['EVIDENCE_DIR']);evidence.mkdir(parents=True,exist_ok=True)
        (evidence/'live.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
        return page(result_view(data,'Kết quả từ ảnh mới tải lên'))
    except Exception as exc:return page('<h1>Chưa thể truy vấn</h1><p>'+str(escape(exc))+'</p><p><a href="/">Chọn ảnh khác để truy vấn</a></p>'),400
@app.get('/database')
def database():
    with sqlite3.connect(DB) as con:
        total=con.execute('SELECT count(*) FROM Images').fetchone()[0];valid=con.execute('SELECT count(*) FROM Features').fetchone()[0]
        rows=con.execute('SELECT i.ImageID,i.ImagePath,i.Status,f.L2Norm,length(f.Vector),f.Vector FROM Images i LEFT JOIN Features f USING(ImageID) ORDER BY i.ImageID LIMIT 6').fetchall()
        check=con.execute('PRAGMA integrity_check').fetchone()[0]
    body=f'<h1>Cơ sở dữ liệu đặc trưng</h1><p class="meta">SQLite · birds.sqlite3 · mã trích xuất gốc feature_extractors.py</p><div class="stats"><div class="stat">Ảnh nguồn<b>{total}</b></div><div class="stat">Vector hợp lệ<b>{valid}</b></div><div class="stat">Số chiều<b>1.460</b></div><div class="stat">Kiểm tra toàn vẹn<b>{check}</b></div></div><h2>Liên kết ảnh và vector</h2><table><tr><th>ImageID</th><th>ImagePath</th><th>Trạng thái</th><th>L2Norm</th><th>BLOB byte</th></tr>'
    for r in rows:body+=f'<tr><td>{r[0]}</td><td>{r[1]}</td><td>{r[2]}</td><td>{r[3]:.8f}</td><td>{r[4]}</td></tr>'
    body+='</table><h2>Các giá trị đầu của vector đã lưu</h2><table><tr><th>ImageID</th>'+''.join(f'<th>f[{i}]</th>' for i in range(6))+'</tr>'
    for r in rows:
        if r[5]:body+=f'<tr><td>{r[0]}</td>'+''.join(f'<td>{v:.8f}</td>' for v in np.frombuffer(r[5],dtype='<f8')[:6])+'</tr>'
    return page(body+'</table><p>Khóa ngoại Features.ImageID → Images.ImageID; khóa ghép (ImageID, ConfigID). Mỗi vector float64 có 1.460 × 8 = 11.680 byte.</p>')
def main():
    import argparse
    parser=argparse.ArgumentParser(description='Nhóm 18 — tìm kiếm ảnh chim theo nội dung')
    parser.add_argument('--port',type=int,default=8766)
    parser.add_argument('--open-browser',action='store_true')
    args=parser.parse_args()
    if args.open_browser:
        import threading,webbrowser
        import urllib.request
        address=f'http://127.0.0.1:{args.port}/'
        try:
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with opener.open(address+'health',timeout=1) as response:running=json.load(response)
            if running==health():
                webbrowser.open(address)
                print('Demo của folder này đang chạy. Đã mở lại trang trình duyệt.')
                return
        except (OSError,ValueError):pass
        timer=threading.Timer(1.5,lambda:webbrowser.open(f'http://127.0.0.1:{args.port}/'))
        timer.daemon=True;timer.start()
    app.run(host='127.0.0.1',port=args.port,debug=False)

if __name__=='__main__':main()
