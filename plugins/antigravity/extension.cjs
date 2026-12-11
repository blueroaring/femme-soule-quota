const vscode = require("vscode");
const fs = require("node:fs");
const path = require("node:path");
const {spawn, spawnSync} = require("node:child_process");
let child;
let pending;
let log;
function python() {
  const candidates = process.platform === "win32" ? [["py","-3.12"],["python"]] :
    [["python3.12"],["/opt/homebrew/bin/python3.12"],["/usr/local/bin/python3.12"],["python3"]];
  for (const [command,...args] of candidates) {
    const r = spawnSync(command,[...args,"-c","import sys;sys.exit(sys.version_info < (3,11))"],{windowsHide:true,timeout:4000});
    if(r.status===0)return [command,args];
  }
  throw Error("请安装 Python 3.12 后再运行「梵·醺儿：显示窗口挂件」。");
}
function prepare(command,args){
  return new Promise((resolve,reject)=>{
    const p=spawn(command,args,{windowsHide:true});
    p.stdout.on("data",x=>log.append(x.toString()));
    p.stderr.on("data",x=>log.append(x.toString()));
    p.on("error",reject);
    p.on("exit",code=>code===0?resolve():reject(Error("依赖安装失败，详见「输出 → 梵·醺儿」。")));
  });
}
async function launch(ctx){
  if(child && child.exitCode===null)return;
  const folder=process.platform==="win32" ? path.join(process.env.LOCALAPPDATA,"FemmeSouleAG") : ctx.globalStorageUri.fsPath;
  fs.mkdirSync(folder,{recursive:true});
  const [command,args]=python();
  await prepare(command,[...args,path.join(ctx.extensionPath,"bootstrap.py"),folder]);
  const exe=path.join(folder,"venv",...(process.platform==="win32"?["Scripts","pythonw.exe"]:["bin","python"]));
  child=spawn(exe,[path.join(ctx.extensionPath,"entry.py")],{windowsHide:true,stdio:["ignore","ignore","pipe"]});
  child.stderr.on("data",x=>log.append(x.toString()));
  child.on("error",e=>vscode.window.showErrorMessage(e.message));
}
exports.activate=ctx=>{
  log=vscode.window.createOutputChannel("梵·醺儿");
  const open=()=>pending || (pending=launch(ctx).catch(e=>vscode.window.showErrorMessage(e.message)).finally(()=>{pending=null;}));
  ctx.subscriptions.push(log,vscode.commands.registerCommand("femmeSoule.open",open));
  return open();
};
exports.deactivate=()=>{if(child && child.exitCode===null)child.kill();};
