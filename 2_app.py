"""Run the image search demo using the installed Python environment."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

def main():
    import argparse,hashlib,json,urllib.request,webbrowser
    if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf-8',errors='replace')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=8766)
    parser.add_argument('--open-browser',action='store_true')
    args=parser.parse_args()
    if args.open_browser:
        address=f'http://127.0.0.1:{args.port}/'
        expected={'project':'bird-search-nhom18','folder_id':hashlib.sha256(str(Path(__file__).resolve().parent).encode('utf-8')).hexdigest()[:20]}
        try:
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with opener.open(address+'health',timeout=1) as response:running=json.load(response)
            if running==expected:
                webbrowser.open(address)
                return
        except (OSError,ValueError):pass
    try:
        import bootstrap
        from app import main as start_server
    except ImportError as exc:
        print(f'Thiếu thư viện: {exc}. Chạy CHAY_DEMO.bat để tạo môi trường và cài requirements.txt.')
        raise SystemExit(3)
    start_server()

if __name__ == '__main__':
    main()
