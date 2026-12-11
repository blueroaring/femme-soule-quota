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


def travel(window, target):
    dpi=host_scale(target[0])
    return (max(0,target[3]/dpi-window.width()-24),
            max(0,target[4]/dpi-window.height()-44))


def coordinates(window,target):
    dx,dy=travel(window,target)
    dpi=host_scale(target[0])
    return (round(target[1]-target[3]+(12+dx*window.anchor[0])*dpi),
            round(target[2]-target[4]+(12+dy*window.anchor[1])*dpi))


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

    def return_to_host(owner):
        # A modal dialog belongs to the renderer process. Hand focus back only
        # when Windows left it here or in the gap after dismissing the dialog.
        hwnd = user.GetForegroundWindow()
        pid = w.DWORD()
        if hwnd:
            user.GetWindowThreadProcessId(hwnd,c.byref(pid))
        if (not hwnd or pid.value==os.getpid()) and user.IsWindow(w.HWND(owner)):
            user.SetForegroundWindow(w.HWND(owner))

    def host_scale(owner):
        return user.GetDpiForWindow(w.HWND(owner))/96 or 1

    def position(window,target):
        x,y=coordinates(window,target)
        dpi=host_scale(target[0])
        user.SetWindowPos(w.HWND(int(window.winId())),None,x,y,round(window.width()*dpi),
                          round(window.height()*dpi),0x14)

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

    def return_to_host(owner):
        from AppKit import NSRunningApplication, NSApplicationActivateIgnoringOtherApps
        front = NSWorkspace.sharedWorkspace().frontmostApplication()
        if not front or front.processIdentifier()!=os.getpid():
            return
        windows = Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionIncludingWindow,owner)
        for window in windows or ():
            if window.get("kCGWindowNumber")==owner:
                app = NSRunningApplication.runningApplicationWithProcessIdentifier_(window["kCGWindowOwnerPID"])
                if app:
                    app.activateWithOptions_(NSApplicationActivateIgnoringOtherApps)
                break

    def host_scale(owner):
        return 1

    def position(window,target):
        window.move(*coordinates(window,target))
