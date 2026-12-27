import threading,time
import cv2
import numpy as np
from .vision import Vision,identify,model_files
from .rules import RuleEngine

class Monitor:
    def __init__(self,store):
        self.store=store; self.lock=threading.RLock(); self.stop_flag=threading.Event(); self.thread=None; self.jpeg=None; self.feature=None; self.feature_at=0.; self.vision=None; self.state={'phase':'idle','demo':False,'fps':0,'detections':{},'alerts':[],'driver':None,'faces':0,'error':'','event_count':0,'scenario':'normal','run_id':0,'voice_events':[]}
    def status(self):
        with self.lock: return {**self.state,'models':model_files()}
    def start(self,camera,conf,device,demo):
        with self.lock:
            if self.thread and self.thread.is_alive(): raise ValueError('İzleme zaten çalışıyor.')
            self.stop_flag.clear(); self.jpeg=None; self.feature=None; self.state.update(phase='starting',demo=demo,fps=0,detections={},alerts=[],driver=None,faces=0,error='',event_count=0,scenario='SafeDriving',run_id=self.state['run_id']+1,voice_events=[])
            self.thread=threading.Thread(target=self.run,args=(camera,conf,device,demo),daemon=True); self.thread.start()
    def stop(self):
        with self.lock:
            self.stop_flag.set()
            if self.state['phase'] in ('starting','running'): self.state['phase']='stopping'
    def scenario(self,scenario):
        with self.lock:
            if not self.state['demo'] or self.state['phase']!='running': raise ValueError('Önce demo modunu başlatın.')
            self.state['scenario']=scenario
    def enroll(self,name):
        with self.lock:
            if self.state['phase']!='running' or self.state['demo'] or self.feature is None or time.monotonic()-self.feature_at>2: raise ValueError('Kamerada tek, net ve yeterince büyük bir yüz bulunmalı.')
            return self.store.enroll(name,self.feature.tobytes())
    def run(self,camera,conf,device,demo):
        cap=None; sid=None; rules=RuleEngine(); gallery=[]; last_gallery=0.; count=0
        try:
            if not demo:
                if self.vision is None: self.vision=Vision()
                cap=cv2.VideoCapture(camera)
                if not cap.isOpened(): raise RuntimeError('Kamera açılamadı. Kamera numarasını ve izinleri kontrol edin.')
                cap.set(cv2.CAP_PROP_FRAME_WIDTH,640); cap.set(cv2.CAP_PROP_FRAME_HEIGHT,480)
                if not self.stop_flag.is_set(): sid=self.store.start()
            with self.lock:
                if not self.stop_flag.is_set(): self.state['phase']='running'
            while not self.stop_flag.is_set():
                begin=time.monotonic()
                if demo:
                    with self.lock: scene=self.state['scenario']
                    frame=np.full((480,640,3),(25,21,17),np.uint8)
                    cv2.rectangle(frame,(22,22),(618,458),(90,100,83),1)
                    cv2.putText(frame,'SIMULATION / KAMERA YOK',(42,70),cv2.FONT_HERSHEY_SIMPLEX,.8,(170,200,190),2)
                    cv2.ellipse(frame,(320,215),(72,90),0,0,360,(90,125,145),-1); cv2.rectangle(frame,(210,305),(430,430),(65,85,100),-1)
                    cv2.rectangle(frame,(240,118),(400,310),(80,200,170),2); cv2.putText(frame,scene,(242,110),cv2.FONT_HERSHEY_SIMPLEX,.7,(100,220,190),2)
                    det={scene:.93}; feat=None; faces=0
                else:
                    ok,raw=cap.read()
                    if not ok: raise RuntimeError('Kamera görüntüsü alınamadı.')
                    frame,det,feat,faces=self.vision.process(raw,conf,device)
                if self.stop_flag.is_set(): break
                t=time.monotonic()
                if not demo and t-last_gallery>1:
                    gallery=self.store.embeddings(); last_gallery=t
                driver=identify(feat,gallery) if not demo else None
                new,active=rules.update(det,t)
                voice_events=[]
                for k,s in new:
                    if sid is not None: self.store.event(sid,driver['id'] if driver else None,k,s)
                    count+=1
                    voice_events.append({'id':count,'kind':k})
                ok,jpeg=cv2.imencode('.jpg',frame,[cv2.IMWRITE_JPEG_QUALITY,80])
                if not ok: raise RuntimeError('Görüntü kodlanamadı.')
                with self.lock:
                    self.jpeg=jpeg.tobytes(); self.feature=feat; self.feature_at=t
                    self.state.update(fps=round(1/max(.12,time.monotonic()-begin),1),detections=det,alerts=active,driver=driver,faces=faces,event_count=count,voice_events=(self.state['voice_events']+voice_events)[-32:])
                self.stop_flag.wait(max(0,.12-(time.monotonic()-begin)))
        except Exception as e:
            with self.lock: self.state.update(phase='error',error=str(e))
        finally:
            if cap is not None: cap.release()
            if sid is not None: self.store.end(sid)
            with self.lock:
                if self.state['phase']!='error': self.state['phase']='idle'
                self.jpeg=None; self.feature=None; self.state.update(fps=0,driver=None,faces=0,detections={},alerts=[])
