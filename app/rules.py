"""Time-based event confirmation; missing detections never imply safety."""
LABELS={'Distracted':'Dikkat dağınıklığı','Drinking':'İçecek tüketimi','Drowsy':'Uyku belirtisi','Eating':'Yemek yeme','PhoneUse':'Telefon kullanımı','SafeDriving':'Güvenli sürüş etiketi','Seatbelt':'Kemer etiketi (doğrulanmadı)','Smoking':'Sigara kullanımı'}
DURATIONS={'Distracted':2.,'Drinking':1.5,'Drowsy':2.,'Eating':1.5,'PhoneUse':1.5,'Smoking':1.5}
class RuleEngine:
    def __init__(self): self.active={}; self.emitted=set(); self.last=None
    def update(self, detections, t):
        if self.last is not None and t-self.last>2.5: self.active.clear(); self.emitted.clear()
        self.last=t
        present={k:v for k,v in detections.items() if k in DURATIONS}
        for k in list(self.active):
            if k not in present: self.active.pop(k); self.emitted.discard(k)
        new=[]
        for k,v in present.items():
            self.active.setdefault(k,t)
            if t-self.active[k]>=DURATIONS[k] and k not in self.emitted:
                self.emitted.add(k); new.append((k,v))
        return new, sorted(self.emitted)
