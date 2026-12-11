"""Build a portable app and smoke-test the frozen Qt runtime."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

base = Path(__file__).resolve().parent
os.chdir(base)
name = "FemmeSoule"
subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
                "--windowed", "--name", name, "--add-data", "assets:assets", "--icon",
                "assets/icon.icns" if sys.platform=="darwin" else "assets/icon.ico", "app.py"], check=True)
dist = base / "dist"
if sys.platform == "darwin":
    bundle = dist / (name+".app")
    exe = bundle / "Contents/MacOS" / name
    subprocess.run([str(exe), "--smoke-test"],check=True,timeout=45)
    import platform
    subprocess.run(["ditto","-c","-k","--sequesterRsrc","--keepParent",str(bundle),
                    str(dist/f"{name}-macOS-{platform.machine()}.zip")],check=True)
else:
    exe = dist / name / (name+".exe")
    subprocess.run([str(exe),"--smoke-test"],check=True,timeout=45)
    shutil.make_archive(str(dist/(name+"-Windows-x64")),"zip",dist,name)
