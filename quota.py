"""Read account quota from the locally installed clients."""
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from queue import Empty, Queue
from threading import Thread
import http.client
import json
import math
import os
import shutil
import ssl
import subprocess
import sys
import time

import psutil


class Unavailable(Exception):
    """A short actionable message suitable for display."""


@dataclass
class Row:
    key: str
    label: str
    percent: float | None = None
    value: str = ""
    reset: float | None = None

    def display(self):
        if self.percent is None:
            return self.value or "—"
        if 0 < self.percent < 0.1:
            return "<0.1%"
        return f"{self.percent:.1f}".removesuffix(".0")+"%"


@dataclass
class Snapshot:
    rows: list[Row]
    timestamp: float = field(default_factory=time.time)


def number(value):
    if isinstance(value, bool):
        return None
    try:
        n = float(value)
        return n if math.isfinite(n) else None
    except (TypeError, ValueError, OverflowError):
        return None


def reset_time(value):
    try:
        if isinstance(value, str):
            value = datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
        if value is not None and 0 < float(value) < 32503680000:
            return float(value)
    except (ValueError, TypeError, OverflowError, OSError):
        pass
    return None


def window_name(minutes, fallback):
    if not isinstance(minutes, int) or minutes < 1:
        return fallback
    if minutes % 1440 == 0:
        return f"{minutes // 1440} 天"
    if minutes % 60 == 0:
        return f"{minutes // 60} 小时"
    return f"{minutes} 分钟"


def parse_codex(data):
    groups = dict(data.get("rateLimitsByLimitId") or {})
    base = data.get("rateLimits") or {}
    if base:
        base_id = base.get("limitId") or "codex"
        groups = {base_id: base, **groups}
    rows = []
    for key, item in groups.items():
        if not isinstance(item, dict):
            continue
        prefix = "" if key == "codex" else (item.get("limitName") or key) + " · "
        for slot, fallback in [("primary", "主窗口"), ("secondary", "次窗口")]:
            w = item.get(slot) or {}
            used = number(w.get("usedPercent"))
            if used is not None and 0 <= used <= 100:
                label = prefix + window_name(w.get("windowDurationMins"), fallback)
                rows.append(Row(key + slot, label, 100 - used, reset=reset_time(w.get("resetsAt"))))
        credits = item.get("credits") or {}
        if credits.get("unlimited") or number(credits.get("balance")) is not None:
            available = "不限量" if credits.get("unlimited") else str(credits["balance"])
            rows.append(Row(key+"credits", prefix+"可用点数", value=available))
        cap = item.get("individualLimit") or {}
        if cap.get("used") is not None and cap.get("limit") is not None:
            unit = {"usd": "USD", "credit": "点"}.get(cap.get("unit") or "credit", str(cap.get("unit")))
            detail = f"已用 {cap['used']} / {cap['limit']} {unit}"
            pct = number(cap.get("remainingPercent")) if cap["limit"] != "unlimited" else None
            rows.append(Row(key+"cap", prefix+"消费上限", pct, detail, reset_time(cap.get("resetsAt"))))
    if not rows:
        raise Unavailable("当前 Codex 账户未提供额度。请在 Codex 中检查登录或供应商设置。")
    return Snapshot(rows)


def codex_binary():
    exe = "codex.exe" if os.name == "nt" else "codex"
    candidates = [os.environ.get("FEMME_CODEX_BIN"), os.environ.get("CODEX_APP_RUNTIME_CLI_PATH"),
                  shutil.which(exe), "/Applications/Codex.app/Contents/Resources/codex",
                  str(Path.home()/"Applications/Codex.app/Contents/Resources/codex"),
                  "/opt/homebrew/bin/codex", "/usr/local/bin/codex"]
    if os.name == "nt":
        package = Path(os.environ.get("APPDATA", ""))/"npm/node_modules/@openai/codex"
        candidates.extend(package.glob("**/bin/codex.exe"))
        candidates.extend(package.glob("**/codex/codex.exe"))
    for path in candidates:
        if path and Path(path).is_file() and (os.name != "nt" or str(path).lower().endswith(".exe")):
            return str(path)
    raise Unavailable("找不到 Codex。请安装 Codex CLI，或在菜单中指定可执行文件。")


def codex_quota():
    try:
        proc = subprocess.Popen([codex_binary(), "app-server"], stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd=Path.home(),
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except OSError:
        raise Unavailable("Codex 无法启动。请检查菜单中指定的可执行文件。") from None
    messages = Queue()

    def listen():
        try:
            for line in proc.stdout:
                try:
                    data = json.loads(line)
                    if isinstance(data, dict) and "id" in data:
                        messages.put(data)
                except (ValueError, UnicodeError):
                    continue
        finally:
            messages.put(None)

    reader = Thread(target=listen, daemon=True)
    reader.start()

    def send(method, params=None, request_id=None):
        body = {"method": method}
        if request_id is not None:
            body["id"] = request_id
        if params is not None:
            body["params"] = params
        proc.stdin.write(json.dumps(body).encode() + b"\n")
        proc.stdin.flush()

    def receive(request_id):
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            try:
                msg = messages.get(timeout=max(0.01, deadline-time.monotonic()))
            except Empty:
                break
            if msg is None:
                raise Unavailable("Codex 已关闭连接。请检查 CLI 版本与登录。")
            if msg.get("id") == request_id:
                if "error" in msg:
                    raise Unavailable("Codex 未返回额度。请在 Codex 中检查登录、网络或供应商用量支持。")
                return msg["result"]
        raise Unavailable("Codex 额度查询超时。可稍后刷新。")

    try:
        send("initialize", {"clientInfo":{"name":"femme_soule_quota","version":"1.0.0"},
                            "capabilities":{}}, 1)
        receive(1)
        send("initialized")
        send("account/rateLimits/read", {}, 2)
        return parse_codex(receive(2))
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.wait()
        reader.join(2)
        proc.stdin.close()
        proc.stdout.close()


def parse_antigravity(status, summary):
    rows = []
    for group in (summary.get("response") or {}).get("groups", []):
        for b in group.get("buckets", []):
            key = b.get("bucketId")
            if not key or b.get("disabled"):
                continue
            if "remainingAmount" in b and "remainingFraction" not in b:
                rows.append(Row(key, key, value=str(b["remainingAmount"]), reset=reset_time(b.get("resetTime"))))
                continue
            frac = number(b.get("remainingFraction", 0))
            if frac is not None and 0 <= frac <= 1:
                rows.append(Row(key, key, frac*100, reset=reset_time(b.get("resetTime"))))
    user = status.get("userStatus") or {}
    for model in (user.get("cascadeModelConfigData") or {}).get("clientModelConfigs", []):
        quota = model.get("quotaInfo")
        if model.get("disabled") or not isinstance(quota, dict):
            continue
        label = model.get("label") or (model.get("modelOrAlias") or {}).get("model")
        frac = number(quota.get("remainingFraction", 0))
        if label and frac is not None and 0 <= frac <= 1:
            rows.append(Row("model:"+label, label, frac*100, reset=reset_time(quota.get("resetTime"))))
    for credit in (user.get("userTier") or {}).get("availableCredits", []):
        kind = credit.get("creditType") or "可用点数"
        if number(credit.get("creditAmount")) is not None:
            rows.append(Row("credit:"+kind, kind, value=str(credit["creditAmount"])))
    plan = user.get("planStatus") or {}
    for kind in ("Prompt", "Flow"):
        available = plan.get(f"available{kind}Credits")
        monthly = (plan.get("planInfo") or {}).get(f"monthly{kind}Credits")
        if number(available) is not None or (number(monthly) or 0) > 0:
            rows.append(Row(kind, kind+" 点数", value=str(available or 0)))
    if not rows:
        raise Unavailable("Antigravity 尚未返回额度。请检查 IDE 中的账户与模型设置。")
    return Snapshot(rows)


def ag_endpoints():
    root = Path.home()/".gemini"
    hubs = [p for folder in ("antigravity", "antigravity-ide")
            for p in (root/folder/"daemon").glob("hub_*.json")]
    for p in sorted(hubs, key=lambda f: f.stat().st_mtime, reverse=True):
        try:
            hub = json.loads(p.read_text(encoding="utf-8"))
            owner = psutil.Process(hub["pid"])
            if owner.name().lower() not in ("agy", "agy.exe") or not hub.get("csrfToken"):
                continue
            for scheme in ("https", "http"):
                port = hub.get(scheme+"Port")
                if isinstance(port, int) and 0 < port <= 65535:
                    yield scheme, port, hub["csrfToken"]
        except (ValueError, KeyError, TypeError, OSError, psutil.Error):
            continue
    for proc in psutil.process_iter(["name"]):
        if not (proc.info["name"] or "").lower().startswith("language_server_"):
            continue
        try:
            args = proc.cmdline()
            if not any("antigravity" in arg.lower() for arg in args):
                continue
            flags = {}
            for i, arg in enumerate(args):
                if arg.startswith("--"):
                    name, sep, value = arg.partition("=")
                    flags[name] = value if sep else next(iter(args[i+1:i+2]), "")
            token = flags.get("--csrf_token")
            if not token:
                continue
            for conn in proc.net_connections(kind="tcp"):
                if conn.status == psutil.CONN_LISTEN and conn.laddr.ip in ("127.0.0.1","0.0.0.0"):
                    for scheme in ("https","http"):
                        yield scheme, conn.laddr.port, token
        except (OSError, psutil.Error):
            continue


def ag_request(endpoint, method, params=None):
    scheme, port, token = endpoint
    if scheme == "https":
        # The IDE uses a self-signed certificate on its private loopback endpoint.
        conn = http.client.HTTPSConnection("127.0.0.1", port, timeout=2,
                                           context=ssl._create_unverified_context())
    else:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
    try:
        conn.request("POST", "/exa.language_server_pb.LanguageServerService/"+method,
                     json.dumps({"metadata":{"ideName":"antigravity","extensionName":"antigravity","locale":"en"}, **(params or {})}),
                     {"Content-Type":"application/json","Connect-Protocol-Version":"1","X-Codeium-Csrf-Token":token})
        response = conn.getresponse()
        if response.status != 200:
            return {}
        data = json.loads(response.read(4_000_000))
        return data if isinstance(data, dict) else {}
    except (OSError, http.client.HTTPException, ValueError):
        return {}
    finally:
        conn.close()


def antigravity_quota():
    found = False
    for endpoint in ag_endpoints():
        found = True
        status = ag_request(endpoint, "GetUserStatus")
        if isinstance(status.get("userStatus"), dict):
            return parse_antigravity(status, ag_request(endpoint, "RetrieveUserQuotaSummary"))
    raise Unavailable("Antigravity 额度服务暂不可用。请重开 IDE 后刷新。" if found else
                      "请打开已登录的 Antigravity IDE，再点刷新。")
