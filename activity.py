"""Read recent host activity locally. Readers retain counters, never conversation text."""
from dataclasses import dataclass
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3

from quota import ag_endpoints, ag_request


STAGES = ("清醒", "微醺", "上头", "烂醉", "满杯")


@dataclass(frozen=True)
class Activity:
    used: int | None = None
    limit: int | None = None
    event: str = ""

    @property
    def percent(self):
        if self.used is None or not self.limit:
            return None
        return min(100., 100 * self.used / self.limit)

    @property
    def stage(self):
        pct = self.percent
        return None if pct is None else sum(pct >= t for t in (15, 30, 60, 80))


def counters(used, limit):
    try:
        used, limit = int(used), int(limit)
        if used >= 0 and limit > 0:
            return Activity(used, limit)
    except (ValueError, TypeError):
        pass
    return Activity()


def result(previous, current, events, baseline):
    if not baseline and previous.stage is not None and current.stage != previous.stage and current.stage is not None:
        events.add("stage")
    order = ("compact", "trim", "abort", "stage", "done", "start")
    event = "" if baseline else next((e for e in order if e in events), "")
    return Activity(current.used, current.limit, event)


class CodexActivity:
    def __init__(self):
        self.path = None
        self.offset = 0
        self.current = Activity()

    def poll(self, baseline=False):
        root = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
        db = root / "state_5.sqlite"
        with closing(sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True, timeout=.5)) as conn:
            paths = conn.execute("""SELECT rollout_path FROM threads WHERE archived=0
                AND source='vscode' AND originator='Codex Desktop'
                ORDER BY updated_at_ms DESC LIMIT 12""")
            files = [Path(p) for p, in paths if p and Path(p).is_file()]
        if not files:
            self.path = None
            return Activity()
        return self.read(max(files, key=lambda p: p.stat().st_mtime_ns), baseline)

    def read(self, path, baseline=False):
        with path.open("rb") as stream:
            size = stream.seek(0, 2)
            # On first sight or after backgrounding, sample the tail without replaying it.
            baseline = baseline or path != self.path or size < self.offset or size-self.offset > 4_000_000
            offset = max(0, size-4_000_000) if baseline else self.offset
            stream.seek(offset)
            if baseline and offset:
                stream.readline()
            current = Activity() if baseline else self.current
            events = set()
            while stream.tell() < size:
                offset = stream.tell()
                line = stream.readline()
                if not line.endswith(b"\n"):
                    stream.seek(offset)
                    break
                # Skip large chat payloads without decoding them.
                if not any(t in line[:180] for t in (b'"event_msg"', b'"compacted"')):
                    continue
                try:
                    record = json.loads(line)
                except ValueError:
                    continue
                data = record.get("payload") or {}
                kind = data.get("type")
                if record.get("type") == "compacted" or kind == "context_compacted":
                    events.add("compact")
                    current = Activity()
                elif kind == "token_count":
                    info = data.get("info") or {}
                    usage = info.get("last_token_usage") or {}
                    sample = counters(usage.get("total_tokens"), info.get("model_context_window"))
                    if sample.limit:
                        current = sample
                elif kind in ("task_started", "task_complete", "turn_aborted"):
                    events.add({"task_started":"start", "task_complete":"done", "turn_aborted":"abort"}[kind])
            self.path, self.offset = path, stream.tell()
        snapshot = result(self.current, current, events, baseline)
        self.current = current
        return snapshot


class AntigravityActivity:
    def __init__(self):
        self.endpoint = None
        self.key = None
        self.signature = None
        self.generators = 0
        self.checkpoint = -1
        self.current = Activity()

    def poll(self, baseline=False):
        reply = ag_request(self.endpoint, "GetAllCascadeTrajectories") if self.endpoint else {}
        if "trajectorySummaries" not in reply:
            self.endpoint = None
            for endpoint in ag_endpoints():
                reply = ag_request(endpoint, "GetAllCascadeTrajectories")
                if "trajectorySummaries" in reply:
                    self.endpoint = endpoint
                    break
        roots = {k:v for k,v in reply.get("trajectorySummaries", {}).items()
                 if not v.get("trajectoryMetadata", {}).get("parentConversationId")}
        if not roots:
            self.key = None
            return Activity()
        key = max(roots, key=lambda k: roots[k].get("lastModifiedTime", ""))
        row = roots[key]
        signature = (row.get("lastModifiedTime"), row.get("stepCount", 0), row.get("status", ""))
        baseline = baseline or key != self.key or signature[1] < (self.signature or ("",0,""))[1]
        if not baseline and signature == self.signature and self.current.limit:
            return self.current
        start = 0 if baseline else max(0, self.generators-1)
        data = ag_request(self.endpoint, "GetCascadeTrajectoryGeneratorMetadata",
                          {"cascadeId":key, "generatorMetadataOffset":start})
        gens = data.get("generatorMetadata", [])
        if not gens:
            self.key = None
            return Activity()
        current = Activity() if baseline else self.current
        checkpoint = -1 if baseline else self.checkpoint
        events = set()
        for i, generator in enumerate(gens, start):
            meta = generator.get("chatModel", {}).get("chatStartMetadata", {})
            window = meta.get("contextWindowMetadata", {})
            sample = counters(window.get("estimatedTokensUsed"), window.get("maxContextTokens"))
            if sample.limit:
                current = sample
            index = meta.get("checkpointIndex", -1)
            if not baseline and i >= self.generators:
                if isinstance(index,int) and index >= 0 and index != checkpoint:
                    events.add("compact")
                if window.get("truncationReason") in ("TRUNCATION_REASON_MAX_TOKEN_LIMIT","TRUNCATION_REASON_MAX_STEP_LIMIT"):
                    events.add("trim")
            if isinstance(index,int) and index >= 0:
                checkpoint = index
        if not baseline and signature[2] != self.signature[2]:
            if signature[2].endswith("_RUNNING"):
                events.add("start")
            elif signature[2].endswith("_IDLE"):
                events.add("done")
        snapshot = result(self.current, current, events, baseline)
        self.current, self.key, self.signature = current, key, signature
        self.generators, self.checkpoint = start + len(gens), checkpoint
        return snapshot
