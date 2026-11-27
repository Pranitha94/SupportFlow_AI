import logging,time,uuid,json
from fastapi import FastAPI,Request,HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from .auth import router as auth_router
from .db import engine
app=FastAPI(title='SupportFlow AI',version='1.0.0')
from .tickets import router as tickets_router
from . import workflow
app.include_router(auth_router)
app.include_router(tickets_router)
from .operations import router as operations_router
app.include_router(operations_router)
from .ai import router as ai_router
app.include_router(ai_router)
@app.exception_handler(HTTPException)
async def http_error(request,exc):
    return JSONResponse(status_code=exc.status_code,content={'error':{'code':str(exc.status_code),'message':exc.detail}})
@app.exception_handler(RequestValidationError)
async def validation_error(request,exc):
    return JSONResponse(status_code=422,content={'error':{'code':'validation','message':'Invalid input','details':[{'field':'.'.join(map(str,e['loc'])),'message':e['msg']} for e in exc.errors()]}})
@app.middleware('http')
async def structured_log(request:Request,call_next):
    start=time.monotonic(); response=await call_next(request)
    request_id=str(uuid.uuid4()); response.headers['X-Request-ID']=request_id
    response.headers['X-Content-Type-Options']='nosniff'
    logging.getLogger('supportflow').info(json.dumps({'request_id':request_id,'method':request.method,'status':response.status_code,'duration_ms':round((time.monotonic()-start)*1000)}))
    return response
@app.get('/api/health')
def health():
    with engine.connect() as c: c.execute(text('SELECT 1'))
    return {'status':'ok','database':engine.dialect.name}
