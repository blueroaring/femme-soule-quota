from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

for name,folder in (("FemmeSoule-Codex.zip","plugin"),("FemmeSoule-Antigravity.vsix","extension")):
    with tempfile.TemporaryDirectory() as tmp:
        with ZipFile(Path("dist")/name) as z:
            z.extractall(tmp)
        subprocess.run([sys.executable,str(Path(tmp)/folder/"entry.py"),"--smoke-test"],check=True,timeout=30)
