"""Evaluate the saved feature database and print aggregate retrieval metrics."""
import sys
sys.dont_write_bytecode = True
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

try:
    import bootstrap
    from scripts.evaluate import main
except ImportError as exc:
    print(f'Thieu thu vien: {exc}. Chay DANH_GIA.bat de cai moi truong.')
    raise SystemExit(3)

if __name__ == '__main__':
    main()
