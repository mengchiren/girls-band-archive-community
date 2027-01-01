"""仅在本机提供查询，静态文件和旧页使用明确的白名单。"""
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from adapters.files.media import PREVIEW_HOST


def create_api(catalog, web, legacy, media=None):
    app = FastAPI(title="少女乐队资料库",docs_url=None,redoc_url=None,openapi_url=None)
    app.add_middleware(TrustedHostMiddleware,allowed_hosts=["127.0.0.1","localhost","testserver"])

    @app.middleware("http")
    async def local(request: Request, call_next):
        response = await call_next(request)
        response.headers["Referrer-Policy"]="no-referrer"
        response.headers["X-Content-Type-Options"]="nosniff"
        response.headers["Cache-Control"]="no-store"
        if not request.url.path.startswith("/legacy/"):
            response.headers["Content-Security-Policy"]=(
                "default-src 'self'; "
                "script-src 'self' 'sha256-VbXbZgbXWNg1+pE+1QVgUCalqkW8mQUWdw1hMMAFMTQ='; "
                "style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
                f"media-src 'self' https://{PREVIEW_HOST}; "
                "object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        return response

    @app.exception_handler(ValueError)
    async def invalid(request,exc):
        return JSONResponse({"detail":str(exc)},status_code=422)

    @app.get("/api/health")
    def health():
        return PlainTextResponse("band-library")

    @app.get("/api/library")
    def library():
        return catalog.index.library()

    @app.get("/api/portraits")
    def portraits():
        return media.portraits() if media is not None else []

    @app.get("/api/music")
    def music():
        return media.music() if media is not None else []

    @app.get("/media/portraits/{world}/{file}")
    def portrait(world: str, file: str):
        asset = media.portrait_file(world, file) if media is not None else None
        if asset is None:
            raise HTTPException(404, "没有该人物图")
        path, mime = asset
        return FileResponse(path, media_type=mime)

    @app.get("/api/search")
    def search(q:str="",folder:str="",category:str="",limit:int=30,offset:int=0):
        return catalog.search(q,folder,category,limit,offset)

    @app.get("/api/doc/{key}")
    def document(key:str):
        try:
            return catalog.index.document(key)
        except KeyError:
            raise HTTPException(404,"未登记该文档")

    @app.get("/api/references")
    def references():
        return catalog.index.references()

    @app.get("/api/context")
    def context(person:str,unit:str,mode:str="perspective",kind:str="fact",medium:str="",review:str="",
                at:str="",evidence:str=""):
        return catalog.context(person=person,unit=unit,mode=mode,kind=kind,medium=medium,
                               review=review,at=at,evidence=evidence)

    @app.get("/legacy/{key}")
    def read_legacy(key:str):
        path = legacy.get(key)
        if not path or not path.is_file():
            raise HTTPException(404)
        if path.suffix==".md":
            return PlainTextResponse(path.read_text("utf-8-sig"))
        return FileResponse(path)

    @app.get("/")
    def home():
        if not (web/"index.html").is_file():
            return PlainTextResponse("资料库接口已就绪，等待本地前端资源。")
        return FileResponse(web/"index.html")

    app.mount("/assets",StaticFiles(directory=web/"assets",check_dir=False))
    return app
