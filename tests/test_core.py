import unittest,tempfile,time
from pathlib import Path
import numpy as np
from app.db import Store
from app.rules import RuleEngine
from app.vision import normalized,identify
from app.monitor import Monitor

class RulesTest(unittest.TestCase):
    def test_duration_and_dedup(self):
        r=RuleEngine(); self.assertEqual(r.update({'Drowsy':.8},0)[0],[])
        self.assertEqual(r.update({'Drowsy':.9},1)[0],[])
        self.assertEqual(r.update({'Drowsy':.9},2)[0],[('Drowsy',.9)])
        self.assertEqual(r.update({'Drowsy':.9},3)[0],[])
        r.update({},4); r.update({'Drowsy':.9},5); self.assertEqual(len(r.update({'Drowsy':.9},7)[0]),1)
    def test_unknown_seatbelt_and_gap(self):
        r=RuleEngine(); r.update({'Seatbelt':.99,'Drowsy':.9},0)
        self.assertEqual(r.update({'Seatbelt':.99,'Drowsy':.9},4)[0],[])
        self.assertEqual(r.update({'Seatbelt':.99},5)[0],[])
class FaceTest(unittest.TestCase):
    def test_match_unknown_and_ambiguous(self):
        f=normalized(np.arange(128)); g=normalized(np.arange(128)[::-1]); d={'id':1,'name':'Test','embedding':f.tobytes()}
        self.assertEqual(identify(f,[d])['id'],1)
        self.assertIsNone(identify(-f,[d])); self.assertIsNone(identify(f,[d,{**d,'id':2}]))
        self.assertIsNone(identify(None,[d]))
class StorageTest(unittest.TestCase):
    def test_crud_and_anonymize(self):
        with tempfile.TemporaryDirectory() as t:
            s=Store(Path(t)/'test.db'); d=s.enroll('Test',bytes(512)); session=s.start(); s.event(session,d,'Drowsy',.9); s.end(session)
            self.assertEqual(s.summary()['events'],1); self.assertEqual(s.events()[0]['driver'],'Test'); s.delete(d); self.assertIsNone(s.events()[0]['driver']); s.clear_events(); self.assertEqual(s.summary()['sessions'],0)
    def test_demo_no_persistence(self):
        with tempfile.TemporaryDirectory() as t:
            s=Store(Path(t)/'test.db'); m=Monitor(s); m.start(0,.5,'cpu',True)
            try:
                end=time.monotonic()+4
                while m.status()['phase']!='running' and time.monotonic()<end: time.sleep(.05)
                m.scenario('PhoneUse'); end=time.monotonic()+5
                while m.status()['event_count']==0 and time.monotonic()<end: time.sleep(.1)
                self.assertEqual(m.status()['event_count'],1); self.assertEqual(s.summary()['events'],0); self.assertIsNotNone(m.jpeg)
                with self.assertRaises(ValueError):m.enroll('Test')
            finally: m.stop(); m.thread.join(5)
            self.assertEqual(m.status()['phase'],'idle')
