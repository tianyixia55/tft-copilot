import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
import proxy


class Journal(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.d=self.tmp.name; self.start='2026-01-01T00:00:00Z'; self.end='2026-01-01T00:00:05Z'
    def cmd(self,*args):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            proxy.main(['--dir',self.d,*args]); return out.getvalue()
    def summarize(self): return proxy.report(proxy.rows(self.d),self.end)
    def record(self,*args): self.cmd('record','--id','SECRET-ID','--received-at',self.start,'--at',self.end,'--outcome','sent','--path','cache',*args)
    def test_exact_boundary_and_duplicate_receipts(self):
        self.record('--message-id','SECRET-MSG','--ready-at','2026-01-01T00:00:04Z'); self.record()
        r=self.summarize(); self.assertEqual((r['sent_n'],r['slow_n'],r['sent_p95_ms']),(1,1,5000)); self.assertEqual(r['slow'][0]['ready_ms'],4000)
        f=Path(self.d)/'events.jsonl'; self.assertEqual(f.stat().st_mode & 0o777,0o600); self.assertNotIn('SECRET',f.read_text())
    def test_threshold_and_failure(self):
        self.record('--sla-ms','5001'); self.cmd('record','--id','2','--received-at',self.start,'--at',self.end,'--outcome','failed'); r=self.summarize(); self.assertEqual(r['outcomes'],{'sent':1,'failed':1}); self.assertEqual(r['slow_n'],1); self.assertEqual(r['slow'][0]['outcome'],'failed')
    def test_recovery_pending_span_and_order(self):
        for _ in range(2): self.cmd('span','--id','1','--stage','retrieval','--token','attempt-1','--ms','203','--status','ok')
        self.assertEqual(self.summarize()['orphans'],1)
        self.cmd('begin','--id','1','--received-at',self.start)
        r=self.summarize()['slow'][0]; self.assertEqual(r['outcome'],'pending'); self.assertEqual(len(r['spans']),1)
        self.cmd('finish','--id','1','--at',self.end,'--outcome','failed'); self.cmd('finish','--id','1','--at','2026-01-01T00:00:10Z','--outcome','sent'); self.assertEqual(self.summarize()['sent_p50_ms'],10000)
    def test_batch_actual_engine_and_scope(self):
        import copilot
        reqs=[dict(op='normalize',text='SECRET QUESTION'),dict(op='traits',scope='wrong')]
        with patch.object(proxy.sys,'stdin',io.StringIO('\n'.join(map(json.dumps,reqs)))):
            out=self.cmd('fast','--id','1','--received-at',self.start)
        self.assertEqual([json.loads(s) for s in out.splitlines()],[copilot.ask(q) for q in reqs]); self.assertNotIn('SECRET QUESTION',(Path(self.d)/'events.jsonl').read_text()); self.assertEqual(self.summarize()['slow'][0]['spans'][0]['route'],'mixed')
    def test_invalid_json_failure_does_not_leak(self):
        with self.assertRaises(ValueError),patch.object(proxy.sys,'stdin',io.StringIO('SECRET-DRAFT')): self.cmd('fast','--id','1','--received-at',self.start)
        self.assertEqual(self.summarize()['outcomes'],{'failed':1}); self.assertNotIn('SECRET',(Path(self.d)/'events.jsonl').read_text())
    def test_concurrent_writes(self):
        ts=[threading.Thread(target=proxy.rows,args=(self.d,[{'i':i}])) for i in range(30)]; [t.start() for t in ts]; [t.join() for t in ts]; self.assertEqual(sorted(r['i'] for r in proxy.rows(self.d)),list(range(30)))
    def test_reject_invalid_inputs(self):
        with self.assertRaises(ValueError): self.record('--sla-ms','nan')
        with self.assertRaises(ValueError): self.record('--ready-at','2026-01-02T00:00:05Z')
        with self.assertRaises(ValueError): proxy.utc('2026-01-01T00:00:00')
        os.chmod(self.d,0o755)
        with self.assertRaises(ValueError): self.record()
