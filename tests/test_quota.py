import http.server
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
import quota
from nebula import token_quota
from app import Corner, compact_rows
from host_window import matches

class QuotaTests(unittest.TestCase):
    def test_codex_windows_credits_and_unlimited_cap(self):
        group={"limitId":"codex","primary":{"usedPercent":18,"windowDurationMins":300},
               "secondary":{"usedPercent":100,"windowDurationMins":10080,"resetsAt":1900000000},
               "credits":{"balance":"0.00"}}
        snap=quota.parse_codex({"rateLimits":group,"rateLimitsByLimitId":{"codex":group,
             "gateway":{"individualLimit":{"unit":"usd","used":"11.01","limit":"unlimited","remainingPercent":100}}}})
        self.assertEqual([(r.label,r.display()) for r in snap.rows[:3]],
                         [("5 小时","82%"),("7 天","0%"),("可用点数","0.00")])
        self.assertEqual(snap.rows[1].reset,1900000000)
        self.assertIsNone(snap.rows[3].percent)
        self.assertIn("USD",snap.rows[3].value)

    def test_missing_quota_is_unavailable(self):
        with self.assertRaises(quota.Unavailable):
            quota.parse_codex({"rateLimits":{"primary":{}}})
        with self.assertRaises(quota.Unavailable):
            quota.parse_antigravity({"userStatus":{}},{})

    def test_antigravity_rpc_and_shared_pool(self):
        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self,*args): pass
            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                if self.headers.get("X-Codeium-Csrf-Token")!="test-only":
                    self.send_error(403)
                    return
                models=[{"label":"A","quotaInfo":{"remainingFraction":.4}},
                        {"label":"B","quotaInfo":{"remainingFraction":.4}},
                        {"label":"C","disabled":True,"quotaInfo":{}}]
                if self.path.endswith("/GetUserStatus"):
                    data={"userStatus":{"cascadeModelConfigData":{"clientModelConfigs":models}}}
                else:
                    data={"response":{"groups":[{"buckets":[{"bucketId":"shared-weekly","window":"weekly",
                          "remainingFraction":.4},{"bucketId":"shared-5h","window":"5h",
                          "resetTime":"2030-01-01T00:00:00Z"}]}]}}
                body=json.dumps(data).encode()
                self.send_response(200)
                self.send_header("Content-Length",str(len(body)))
                self.end_headers()
                self.wfile.write(body)
        with http.server.HTTPServer(("127.0.0.1",0),Handler) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                with patch("quota.ag_endpoints",return_value=[("http",server.server_port,"test-only")]):
                    rows=quota.antigravity_quota().rows
            finally:
                server.shutdown()
                thread.join()
        self.assertEqual([r.display() for r in rows],["40%","0%","40%","40%"])
        self.assertIsNotNone(rows[1].reset)

    def test_nebula_unlimited_and_empty_grant(self):
        r=token_quota({"unlimited_quota":True,"total_used":20}).rows
        self.assertEqual(r[0].display(),"不限量")
        self.assertEqual(r[1].display(),"20")
        self.assertEqual(token_quota({"total_available":35,"total_granted":100}).rows[0].percent,35)
        self.assertIsNone(token_quota({"total_available":0,"total_granted":0}).rows[0].percent)

    def test_corner_media_and_host_scope(self):
        from PySide6.QtGui import QMovie
        from app import MEDIA, REACTIONS
        app = QApplication.instance() or QApplication([])
        pet = Corner("Codex")
        self.assertFalse(pet.idle.isNull())
        self.assertFalse(pet.isVisible())
        self.assertFalse(pet.expanded)
        for cut in REACTIONS:
            self.assertTrue(QMovie(str(MEDIA/(cut+".gif"))).isValid())
            self.assertTrue((MEDIA/(cut+".wav")).is_file())
        self.assertTrue(matches("Codex","C:/WindowsApps/OpenAI.Codex_123/app/ChatGPT.exe"))
        self.assertFalse(matches("Codex","C:/Other/ChatGPT.exe"))
        self.assertFalse(matches("Antigravity","C:/Other/Codex.exe"))
        pet.close()
