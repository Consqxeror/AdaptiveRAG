"""Bound request bodies before decoding, including chunked requests."""
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse

class UploadBodyLimit:
    def __init__(self, app, max_bytes=26*1024*1024, json_bytes=2*1024*1024):
        self.app=app; self.max_bytes=max_bytes; self.json_bytes=json_bytes

    async def __call__(self, scope, receive, send):
        if scope['type']!='http' or scope.get('method') not in ('POST','PUT','PATCH','DELETE'):
            return await self.app(scope,receive,send)
        limit=self.max_bytes if scope.get('path','').rstrip('/')=='/api/v1/documents/upload' else self.json_bytes
        headers=dict(scope.get('headers',[]))
        try:
            length=int(headers.get(b'content-length',b'0'))
            if length<0:raise ValueError
        except ValueError:
            return await JSONResponse({'detail':'Invalid content length'},400)(scope,receive,send)
        if length>limit:
            return await JSONResponse({'detail':'Request body exceeds limit'},413)(scope,receive,send)
        size=0
        async def bounded():
            nonlocal size
            message=await receive()
            if message['type']=='http.request':
                size+=len(message.get('body',b''))
                if size>limit:raise HTTPException(413,'Request body exceeds limit')
            return message
        await self.app(scope,bounded,send)
