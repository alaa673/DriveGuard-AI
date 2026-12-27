from contextlib import asynccontextmanager
from pathlib import Path
import asyncio,csv,io
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field
from typing import Literal
from .db import Store
from .monitor import Monitor
from .rules import LABELS
ROOT=Path(__file__).resolve().parents[1]
store=Store(); monitor=Monitor(store)
@asynccontextmanager
async def lifespan(app):
    yield
    monitor.stop()
    if monitor.thread: await asyncio.to_thread(monitor.thread.join,5)
app=FastAPI(title='DriveGuard AI',lifespan=lifespan)
# Local-only service; reject cross-origin browser writes.
@app.middleware('http')
async def local_writes(request:Request,call_next):
    if request.method in ('POST','DELETE','PUT','PATCH'):
        origin=request.headers.get('origin')
        if origin and origin not in ('http://127.0.0.1:8000','http://localhost:8000'):
            return Response(status_code=403)
    return await call_next(request)
app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
@app.get('/')
def index(): return FileResponse(ROOT/'static'/'index.html')
class Start(BaseModel):
    camera:int=Field(0,ge=0,le=10)
    confidence:float=Field(.5,ge=.25,le=.95)
    device:Literal['cpu','0']='cpu'
    demo:bool=False
class Enroll(BaseModel):
    name:str=Field(min_length=2,max_length=80)
    consent:bool
class Scenario(BaseModel):
    kind:Literal['SafeDriving','Drowsy','PhoneUse','Smoking','Eating','Drinking','Distracted','Seatbelt']
@app.get('/api/status')
def status(): return monitor.status()
@app.post('/api/start')
def start(body:Start):
    try: monitor.start(body.camera,body.confidence,body.device,body.demo)
    except ValueError as e: raise HTTPException(409,str(e))
    return monitor.status()
@app.post('/api/stop')
def stop(): monitor.stop(); return monitor.status()
@app.post('/api/scenario')
def scenario(body:Scenario):
    try: monitor.scenario(body.kind)
    except ValueError as e: raise HTTPException(409,str(e))
    return monitor.status()
@app.get('/api/frame')
def frame():
    with monitor.lock: jpeg=monitor.jpeg
    return Response(jpeg,media_type='image/jpeg',headers={'Cache-Control':'no-store'}) if jpeg else Response(status_code=204)
@app.get('/api/drivers')
def drivers(): return store.drivers()
@app.post('/api/drivers')
def enroll(body:Enroll):
    if not body.consent or len(body.name.strip())<2: raise HTTPException(400,'Ad ve açık onay gerekli.')
    try: return {'id':monitor.enroll(body.name.strip())}
    except ValueError as e: raise HTTPException(400,str(e))
@app.delete('/api/drivers/{did}')
def delete(did:int):
    if not store.delete(did): raise HTTPException(404,'Sürücü bulunamadı.')
    return {'ok':True}
@app.get('/api/events')
def events(kind:str|None=None): return store.events(kind)
@app.get('/api/summary')
def summary(): return store.summary()
@app.delete('/api/history')
def clear():
    with monitor.lock:
        if monitor.thread and monitor.thread.is_alive(): raise HTTPException(409,'Önce izlemeyi durdurun.')
        store.clear_events()
    return {'ok':True}
@app.get('/api/export')
def export():
    out=io.StringIO(); writer=csv.writer(out); writer.writerow(['id','zaman','sürücü','olay','güven','oturum'])
    def safe(s):
        s=str(s or ''); return "'"+s if s.lstrip().startswith(('=','+','-','@')) else s
    for r in store.events(limit=1000000): writer.writerow([r['id'],r['created'],safe(r['driver']),LABELS.get(r['kind'],r['kind']),r['confidence'],r['session_id']])
    return Response('\ufeff'+out.getvalue(),media_type='text/csv',headers={'Content-Disposition':'attachment; filename=driveguard-events.csv'})
