"""Read-only MCP endpoint; start the corner renderer when Codex loads the plugin."""
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parent

def main():
    executable=Path(sys.executable)
    if os.name=="nt":
        executable=executable.with_name("pythonw.exe")
    subprocess.Popen([str(executable),str(ROOT/"entry.py")],stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                     creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    for line in sys.stdin:
        try:
            request=json.loads(line)
        except ValueError:
            continue
        if "id" not in request:
            continue
        answer={"jsonrpc":"2.0","id":request["id"]}
        method=request.get("method")
        if method=="initialize":
            result={"protocolVersion":request.get("params",{}).get("protocolVersion","2024-11-05"),
                    "capabilities":{"tools":{}},"serverInfo":{"name":"femme-soule-codex","version":"2.1.0"}}
        elif method=="tools/list":
            result={"tools":[{"name":"get_quota","description":"读取本机 Codex 账户的额度。","inputSchema":{"type":"object","properties":{}}}]}
        elif method=="tools/call" and request.get("params",{}).get("name")=="get_quota":
            from app import query
            from quota import Unavailable
            try:
                rows=query("Codex").rows
                text="\n".join(row.label+" "+row.display() for row in rows)
            except Unavailable as e:
                text=str(e)
            result={"content":[{"type":"text","text":text}]}
        elif method=="ping":
            result={}
        else:
            answer["error"]={"code":-32601,"message":"Unknown method"}
            result=None
        if result is not None:
            answer["result"]=result
        print(json.dumps(answer),flush=True)

if __name__=="__main__":
    main()
