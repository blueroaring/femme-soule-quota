"""Visible client area of the foreground host, in native screen coordinates."""
import os
import sys
from pathlib import Path


def matches(host, executable):
    path = str(executable).replace("\\", "/").lower()
    leaf = path.rsplit("/",1)[-1]
    if host == "Codex":
        return leaf in ("codex.exe","codex") or (leaf in ("chatgpt.exe","chatgpt") and
                ("openai.codex_" in path or "/codex.app/" in path))
    return leaf in ("antigravity ide.exe","antigravity.exe","antigravity ide","antigravity")


if os.name == "nt":
    import ctypes as c
    from ctypes import wintypes as w
    import psutil

    user = c.WinDLL("user32", use_last_error=True)
    user.GetForegroundWindow.restype = w.HWND
    user.GetWindowThreadProcessId.argtypes = [w.HWND,c.POINTER(w.DWORD)]
    user.GetClientRect.argtypes = [w.HWND,c.POINTER(w.RECT)]
    user.ClientToScreen.argtypes = [w.HWND,c.POINTER(w.POINT)]
    user.GetAncestor.argtypes = [w.HWND,w.UINT]
    user.GetAncestor.restype = w.HWND
    user.IsIconic.argtypes = [w.HWND]
    user.SetWindowLongPtrW.argtypes = [w.HWND,c.c_int,c.c_ssize_t]
    user.SetWindowLongPtrW.restype = c.c_ssize_t

    def foreground(host):
        hwnd = user.GetForegroundWindow()
        if not hwnd:
            return None
        hwnd = user.GetAncestor(hwnd,3) or hwnd
        pid = w.DWORD()
        user.GetWindowThreadProcessId(hwnd,c.byref(pid))
        try:
            if not matches(host,psutil.Process(pid.value).exe()) or user.IsIconic(hwnd):
                return None
        except psutil.Error:
            return None
        rect, origin = w.RECT(), w.POINT()
        if not user.GetClientRect(hwnd,c.byref(rect)) or not user.ClientToScreen(hwnd,c.byref(origin)):
            return None
        return hwnd, origin.x+rect.right, origin.y+rect.bottom, rect.right, rect.bottom

    def attach(window, owner):
        user.SetWindowLongPtrW(int(window.winId()),-8,owner)

    def position(window,target):
        owner,x,y,width,height = target
        # Position in physical pixels on Windows; Qt geometry uses logical units.
        dpi = user.GetDpiForWindow(w.HWND(owner)) / 96 or 1
        width_px,height_px = round(window.width()*dpi),round(window.height()*dpi)
        user.SetWindowPos(w.HWND(int(window.winId())),None,x-width_px-round(12*dpi),
                          y-height_px-round(32*dpi),width_px,height_px,0x14)

elif sys.platform == "darwin":
    import Quartz
    from AppKit import NSWorkspace

    def foreground(host):
        app = NSWorkspace.sharedWorkspace().frontmostApplication()
        if not app or not app.executableURL() or not matches(host,app.executableURL().path()):
            return None
        windows = Quartz.CGWindowListCopyWindowInfo(
            Quartz.kCGWindowListOptionOnScreenOnly | Quartz.kCGWindowListExcludeDesktopElements,
            Quartz.kCGNullWindowID)
        for item in windows:
            if item.get("kCGWindowOwnerPID") != app.processIdentifier() or item.get("kCGWindowLayer") != 0:
                continue
            b = item["kCGWindowBounds"]
            if b["Width"] >= 280 and b["Height"] >= 180:
                return (item["kCGWindowNumber"],b["X"]+b["Width"],b["Y"]+b["Height"],b["Width"],b["Height"])
        return None

    def attach(window, owner):
        pass

    def position(window,target):
        window.move(round(target[1]-window.width()-12),round(target[2]-window.height()-32))
