import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from activity import CodexActivity, AntigravityActivity


def token(n):
    return {"type":"event_msg","payload":{"type":"token_count","info":{
        "model_context_window":1000,"last_token_usage":{"total_tokens":n}}}}


class ActivityTest(unittest.TestCase):
    def test_partial_line_switch_and_no_replay(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"session"
            def write(item):
                with path.open("ab") as f:
                    f.write(json.dumps(item).encode()+b"\n")
            write(token(860))
            watcher = CodexActivity()
            self.assertEqual(watcher.read(path).event,"")
            write({"type":"compacted","payload":{}})
            with path.open("ab") as stream:
                stream.write(json.dumps(token(240)).encode())
            self.assertEqual(watcher.read(path).event,"compact")
            with path.open("ab") as stream:
                stream.write(b"\n")
            self.assertEqual(watcher.read(path).percent,24)
            self.assertEqual(watcher.read(path).event,"")
            write(token(500))
            self.assertEqual(watcher.read(path).event,"stage")
            other = Path(folder)/"other"
            other.write_bytes(path.read_bytes())
            self.assertEqual(watcher.read(other).event,"")
            write({"type":"compacted","payload":{}})
            self.assertEqual(watcher.read(path,baseline=True).event,"")

    def test_antigravity_reports_explicit_trimming_once(self):
        watcher = AntigravityActivity()
        watcher.endpoint = ("local",)
        generators = []
        def add(used, **extra):
            generators.append({"chatModel":{"chatStartMetadata":{"contextWindowMetadata":{
                "estimatedTokensUsed":used,"maxContextTokens":1000,**extra}}}})
        def rpc(ep,method,params=None):
            if params:
                return {"generatorMetadata":generators[params["generatorMetadataOffset"]:]}
            return {"trajectorySummaries":{"a":{"stepCount":len(generators)}}}
        with patch("activity.ag_request",side_effect=rpc):
            add(950)
            self.assertEqual(watcher.poll().event,"")
            add(180)
            self.assertEqual(watcher.poll().event,"stage")
            add(170,truncationReason="TRUNCATION_REASON_MAX_TOKEN_LIMIT")
            self.assertEqual(watcher.poll().event,"trim")
            self.assertEqual(watcher.poll().event,"")
