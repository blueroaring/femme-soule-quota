"""Emit the two platform-independent plugin downloads."""
from pathlib import Path
import json
from zipfile import ZipFile, ZIP_DEFLATED

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"dist"
RUNTIME=["app.py","activity.py","wine_list.py","preferences.py","host_window.py","quota.py","nebula.py","requirements.txt","LICENSE","FAN-WORK-NOTICE.md","MEDIA-NOTICE.md"]


def add(z, filename, dest):
    z.write(ROOT/filename,dest)


def runtime(z,prefix):
    for name in RUNTIME:
        add(z,name,prefix+name)
    for path in sorted((ROOT/"media").glob("*")):
        add(z,path,prefix+"media/"+path.name)


def build():
    OUT.mkdir(exist_ok=True)
    with ZipFile(OUT/"FemmeSoule-Codex.zip","w",ZIP_DEFLATED) as z:
        runtime(z,"plugin/")
        for name in ("entry.py","bridge.py",".codex-plugin/plugin.json"):
            add(z,"plugins/codex/"+name,"plugin/"+name)
        for src,dest in [("plugins/codex/install.py","install.py"),("tools/bootstrap.py","bootstrap.py"),
                         ("requirements.txt","requirements.txt"),("docs/Codex.md","README.md")]:
            add(z,src,dest)
    manifest=json.loads((ROOT/"plugins/antigravity/package.json").read_text("utf-8-sig"))
    with ZipFile(OUT/"FemmeSoule-Antigravity.vsix","w",ZIP_DEFLATED) as z:
        runtime(z,"extension/")
        for name in ("extension.cjs","entry.py","package.json"):
            add(z,"plugins/antigravity/"+name,"extension/"+name)
        add(z,"tools/bootstrap.py","extension/bootstrap.py")
        add(z,"docs/Antigravity.md","extension/README.md")
        z.writestr("extension.vsixmanifest",f'''<?xml version="1.0" encoding="utf-8"?>
<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011">
<Metadata><Identity Language="en-US" Id="{manifest["name"]}" Version="{manifest["version"]}" Publisher="blueroaring"/>
<DisplayName>梵·醺儿 · Antigravity</DisplayName><Description>Antigravity 窗口额度挂件</Description>
<Categories>Other</Categories><Properties><Property Id="Microsoft.VisualStudio.Code.Engine" Value="^1.85.0"/>
<Property Id="Microsoft.VisualStudio.Code.ExtensionKind" Value="ui"/></Properties></Metadata>
<Installation><InstallationTarget Id="Microsoft.VisualStudio.Code"/></Installation><Dependencies/>
<Assets><Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" Addressable="true"/></Assets></PackageManifest>''')
        types={"vsixmanifest":"text/xml","json":"application/json","cjs":"application/javascript","py":"text/plain",
               "txt":"text/plain","md":"text/markdown","png":"image/png","gif":"image/gif","wav":"audio/wav","ttf":"font/ttf"}
        z.writestr("[Content_Types].xml",'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'+
                   ''.join(f'<Default Extension="{k}" ContentType="{v}"/>' for k,v in types.items())+'</Types>')
    return OUT


if __name__=="__main__":
    print(build())
