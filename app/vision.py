from pathlib import Path
import cv2
import numpy as np
from .rules import LABELS
ROOT=Path(__file__).resolve().parents[1]
FILES={'behavior':'driver_behavior.pt','face':'face_detection_yunet_2023mar.onnx','recognition':'face_recognition_sface_2021dec.onnx'}
def model_files():
    return {k:{'file':v,'available':(ROOT/'models'/v).is_file()} for k,v in FILES.items()}
def normalized(feature):
    v=np.asarray(feature,dtype=np.float32).reshape(-1)
    norm=np.linalg.norm(v)
    if v.size!=128 or not np.isfinite(norm) or norm<1e-8: raise ValueError('Geçersiz yüz vektörü.')
    return v/norm

def identify(feature, gallery, threshold=.50, margin=.08):
    if feature is None: return None
    ranked=sorted(((float(feature@np.frombuffer(d['embedding'],dtype=np.float32)),d) for d in gallery),key=lambda x:x[0],reverse=True)
    if not ranked or ranked[0][0]<threshold or (len(ranked)>1 and ranked[0][0]-ranked[1][0]<margin): return None
    s,d=ranked[0]; return {'id':d['id'],'name':d['name'],'similarity':round(s,3)}
class Vision:
    def __init__(self):
        missing=[x['file'] for x in model_files().values() if not x['available']]
        if missing: raise RuntimeError('Eksik model: '+', '.join(missing))
        from ultralytics import YOLO
        self.behavior=YOLO(str(ROOT/'models'/FILES['behavior']))
        self.face=cv2.FaceDetectorYN.create(str(ROOT/'models'/FILES['face']),'',(640,480),.85,.3,5000)
        self.rec=cv2.FaceRecognizerSF.create(str(ROOT/'models'/FILES['recognition']),'')
    def process(self, frame, conf, device):
        result=self.behavior.predict(frame,conf=conf,imgsz=640,device=device,verbose=False)[0]
        detections={}; annotated=frame.copy()
        for b in result.boxes:
            k=result.names[int(b.cls.item())]; s=float(b.conf.item()); detections[k]=max(s,detections.get(k,0))
            x,y,x2,y2=map(int,b.xyxy[0].tolist()); color=(70,195,170) if k in ('SafeDriving','Seatbelt') else (80,145,250)
            cv2.rectangle(annotated,(x,y),(x2,y2),color,2); cv2.putText(annotated,f'{k} {s:.2f}',(x,max(18,y-6)),cv2.FONT_HERSHEY_SIMPLEX,.5,color,2)
        h,w=frame.shape[:2]; self.face.setInputSize((w,h)); _,faces=self.face.detect(frame)
        n=0 if faces is None else len(faces); feature=None
        if n==1:
            f=faces[0]; x,y,fw,fh=map(int,f[:4]); cv2.rectangle(annotated,(x,y),(x+fw,y+fh),(255,210,90),1)
            if min(fw,fh)>=70:
                feature=normalized(self.rec.feature(self.rec.alignCrop(frame,f)))
        return annotated,detections,feature,n
