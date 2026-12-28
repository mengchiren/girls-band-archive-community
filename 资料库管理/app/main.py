"""从任意工作目录启动本地工具。"""
from pathlib import Path
import sys
import sqlite3

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE))
from adapters.cli.commands import arguments, run
from adapters.files.media import DIRECTORY, MediaFiles
from adapters.files.source import Files, LEGACY
from adapters.stores.sqlite import SQLiteIndex
from application.catalog.use_case import Catalog


def main():
    options = arguments()
    cmd = options.pop("cmd")
    target = BASE/"var"/("trial.sqlite3" if cmd=="trial" else "index.sqlite3")
    catalog = Catalog(Files(BASE),SQLiteIndex(target))
    if cmd=="serve":
        import uvicorn
        import urllib.request
        import threading
        import time
        import webbrowser
        from adapters.api.web import create_api
        port=options["port"]
        url=f"http://127.0.0.1:{port}/"
        def ready():
            try:
                with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url+"api/health",timeout=1) as r:
                    return r.read()==b"band-library"
            except OSError:
                return False
        if options["open"] and ready():
            webbrowser.open(url)
            return
        if not target.is_file():
            catalog.build()
        elif any(catalog.diff().values()) or catalog.index.meta("registry") != catalog.source.registry():
            print("资料已有变动。现在提供上一次通过校验的索引，可以运行 build 更新。",flush=True)
        if options["open"]:
            def show():
                for _ in range(60):
                    if ready():
                        webbrowser.open(url)
                        return
                    time.sleep(0.2)
            threading.Thread(target=show,daemon=True).start()
        api = create_api(catalog, BASE/"web", {v:BASE.parent/k for k,v in LEGACY.items()},
                         MediaFiles(BASE.parent/DIRECTORY))
        uvicorn.run(api,host="127.0.0.1",port=port,access_log=False)
    else:
        run(catalog,cmd,options)


if __name__=="__main__":
    try:
        main()
    except (ValueError,OSError,sqlite3.Error,KeyError) as exc:
        print(f"操作失败　{exc}",file=sys.stderr)
        raise SystemExit(1)
