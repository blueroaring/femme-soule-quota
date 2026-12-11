"""Install only the Codex plugin from its unzipped release."""
from pathlib import Path
import argparse
import json
import os
import shutil
import subprocess
import sys
from bootstrap import prepare, python_at

NAME="femme-soule-codex"
ROOT=Path(__file__).resolve().parent
DEST=(Path(os.environ["LOCALAPPDATA"]) if os.name=="nt" else Path.home()/"Library/Application Support")/"FemmeSouleCodex"


def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding="utf-8")


def cli():
    for path in (os.environ.get("CODEX_APP_RUNTIME_CLI_PATH"),shutil.which("codex.exe" if os.name=="nt" else "codex"),
                 shutil.which("codex.cmd"),"/Applications/Codex.app/Contents/Resources/codex"):
        if path and Path(path).is_file():
            return str(path)
    raise SystemExit("请先安装并启动 Codex 或将 Codex CLI 加入 PATH。")


def install():
    binary=prepare(ROOT,DEST)
    market=DEST/"marketplace"
    plugin=market/NAME
    shutil.copytree(ROOT/"plugin",plugin,dirs_exist_ok=True)
    # Executable and script paths stay stable across marketplace cache generations.
    write(plugin/".mcp.json",{"mcpServers":{NAME:{"command":str(binary),
          "args":["-u",str(plugin/"bridge.py")]}}})
    write(market/".agents/plugins/marketplace.json",{"name":"femme-soule",
        "interface":{"displayName":"万魔殿酒单"},"plugins":[{"name":NAME,
        "source":{"source":"local","path":"./"+NAME},"policy":{"installation":"AVAILABLE",
        "authentication":"ON_INSTALL"},"category":"Productivity"}]})
    command=cli()
    subprocess.run([command,"plugin","marketplace","add",str(market)],check=True)
    subprocess.run([command,"plugin","add",NAME+"@femme-soule"],check=True)
    proc=subprocess.Popen([str(python_at(DEST/"venv",True)),str(plugin/"entry.py")],
         stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
         creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),start_new_session=os.name!="nt")
    print("Codex 插件已安装。切回 Codex 主窗口，点击右下角的梵·醺儿。")


if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8",errors="replace")
    parser=argparse.ArgumentParser()
    parser.add_argument("--uninstall",action="store_true")
    if parser.parse_args().uninstall:
        subprocess.run([cli(),"plugin","remove",NAME+"@femme-soule"],check=True)
        subprocess.run([cli(),"plugin","marketplace","remove","femme-soule"],check=True)
        (DEST/"marketplace"/NAME/"disabled").touch()
        print("已卸载；本地运行目录可在插件退出后删除：",DEST)
    else:
        (DEST/"marketplace"/NAME/"disabled").unlink(missing_ok=True)
        install()
