"""APINebula token quota for a Codex provider explicitly configured at its official origin."""
import json
import os
from pathlib import Path
import tomllib
from urllib.parse import urlsplit
from urllib.request import build_opener, Request, HTTPRedirectHandler
from urllib.error import URLError
from quota import Row, Snapshot, Unavailable, number


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def token_quota(data):
    left, total, used = (number(data.get(k)) for k in ("total_available","total_granted","total_used"))
    if data.get("unlimited_quota") is True:
        return Snapshot([Row("nebula", "APINebula · 令牌上限", value="不限量"),
                         *([Row("nebula-used","累计已用配额",value=f"{used:,.0f}")] if used is not None else [])])
    if left is None or left < 0:
        raise Unavailable("APINebula 暂未提供令牌剩余额度。")
    pct = min(100,100*left/total) if total is not None and total > 0 else None
    return Snapshot([Row("nebula","APINebula · 令牌额度",pct,f"{left:,.0f} 配额单位")])


def configured_quota():
    home = Path(os.environ.get("CODEX_HOME") or Path.home()/".codex")
    try:
        cfg = tomllib.loads((home/"config.toml").read_text("utf-8-sig"))
        provider = (cfg.get("model_providers") or {}).get(cfg.get("model_provider"), {})
        url = urlsplit(provider.get("base_url",""))
        if url.scheme != "https" or url.netloc != "apinebula.ai":
            return None
        env_key = provider.get("env_key")
        if env_key:
            token = os.environ.get(env_key)
        else:
            token = json.loads((home/"auth.json").read_text("utf-8-sig")).get("OPENAI_API_KEY")
        if not token:
            return None
    except (OSError, TypeError, ValueError):
        return None
    req = Request("https://apinebula.ai/api/usage/token/",headers={"Authorization":"Bearer "+token,"User-Agent":"FemmeSouleQuota/1.0"})
    try:
        with build_opener(NoRedirect()).open(req,timeout=8) as response:
            result = json.load(response)
        if not isinstance(result.get("data"),dict):
            raise ValueError()
        return token_quota(result["data"])
    except (URLError, OSError, ValueError):
        raise Unavailable("APINebula 额度读取失败，请检查网络及当前令牌。") from None
