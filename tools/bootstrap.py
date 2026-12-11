"""Creates a private Python environment for one installed plugin."""
from pathlib import Path
import os
import subprocess
import sys
import venv


def python_at(folder, gui=False):
    if os.name=="nt":
        return folder/"Scripts"/("pythonw.exe" if gui else "python.exe")
    return folder/"bin/python"


def prepare(root, destination):
    if sys.version_info < (3,11):
        raise SystemExit("Install Python 3.12 or later, then retry.")
    folder=destination/"venv"
    binary=python_at(folder)
    requirements=(root/"requirements.txt").read_bytes()
    marker=destination/"installed-requirements.txt"
    if not binary.exists():
        venv.EnvBuilder(with_pip=True).create(folder)
    if not marker.exists() or marker.read_bytes()!=requirements:
        subprocess.run([str(binary),"-m","pip","install","--disable-pip-version-check",
                        "-r",str(root/"requirements.txt")],check=True)
        marker.write_bytes(requirements)
    return binary


if __name__=="__main__":
    prepare(Path(__file__).resolve().parent,Path(sys.argv[1]))
