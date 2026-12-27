from contextlib import contextmanager
from pathlib import Path
import sqlite3
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]

def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')

class Store:
    def __init__(self, path=ROOT/'data'/'driveguard.db'):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as c:
            c.executescript('''
            CREATE TABLE IF NOT EXISTS drivers(id INTEGER PRIMARY KEY, name TEXT NOT NULL, embedding BLOB NOT NULL, created TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS sessions(id INTEGER PRIMARY KEY, started TEXT NOT NULL, ended TEXT);
            CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, session_id INTEGER NOT NULL REFERENCES sessions(id), driver_id INTEGER REFERENCES drivers(id) ON DELETE SET NULL, kind TEXT NOT NULL, confidence REAL NOT NULL, created TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS event_created ON events(created);
            ''')
            c.execute('UPDATE sessions SET ended=? WHERE ended IS NULL',(now(),))
    @contextmanager
    def connect(self):
        c=sqlite3.connect(self.path, timeout=10)
        c.row_factory=sqlite3.Row
        c.execute('PRAGMA foreign_keys=ON')
        try:
            with c: yield c
        finally: c.close()
    def start(self):
        with self.connect() as c: return c.execute('INSERT INTO sessions(started) VALUES(?)',(now(),)).lastrowid
    def end(self, sid):
        with self.connect() as c: c.execute('UPDATE sessions SET ended=? WHERE id=? AND ended IS NULL',(now(),sid))
    def enroll(self,name,embedding):
        with self.connect() as c: return c.execute('INSERT INTO drivers(name,embedding,created) VALUES(?,?,?)',(name,embedding,now())).lastrowid
    def drivers(self):
        with self.connect() as c: return [dict(r) for r in c.execute('SELECT id,name,created FROM drivers ORDER BY id DESC')]
    def embeddings(self):
        with self.connect() as c: return [dict(r) for r in c.execute('SELECT id,name,embedding FROM drivers')]
    def delete(self,did):
        with self.connect() as c: return c.execute('DELETE FROM drivers WHERE id=?',(did,)).rowcount
    def event(self,sid,did,kind,conf):
        with self.connect() as c:
            if did is not None and not c.execute('SELECT 1 FROM drivers WHERE id=?',(did,)).fetchone(): did=None
            return c.execute('INSERT INTO events(session_id,driver_id,kind,confidence,created) VALUES(?,?,?,?,?)',(sid,did,kind,conf,now())).lastrowid
    def events(self,kind=None,limit=200):
        with self.connect() as c:
            q='SELECT e.id,e.kind,e.confidence,e.created,e.session_id,d.name AS driver FROM events e LEFT JOIN drivers d ON e.driver_id=d.id'
            return [dict(r) for r in c.execute(q+(' WHERE e.kind=?' if kind else '')+' ORDER BY e.id DESC LIMIT ?', ((kind,limit) if kind else (limit,)))]
    def summary(self):
        with self.connect() as c:
            return {'events':c.execute('SELECT COUNT(*) FROM events').fetchone()[0], 'drivers':c.execute('SELECT COUNT(*) FROM drivers').fetchone()[0], 'sessions':c.execute('SELECT COUNT(*) FROM sessions').fetchone()[0], 'counts':{r[0]:r[1] for r in c.execute('SELECT kind,COUNT(*) FROM events GROUP BY kind')}}
    def clear_events(self):
        with self.connect() as c: c.execute('DELETE FROM events'); c.execute('DELETE FROM sessions')
