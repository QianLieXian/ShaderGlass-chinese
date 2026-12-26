"""Live menu and button checks for each built EXE on a Windows runner."""
from __future__ import annotations
import ctypes as c
import os
from ctypes import wintypes as w
from pathlib import Path
import re
import subprocess
import sys
import time
from build_locale import load

user = c.WinDLL("user32", use_last_error=True)
gdi = c.WinDLL("gdi32", use_last_error=True)

def bind(dll, name, result, *args):
    fn = getattr(dll, name)
    fn.restype = result
    fn.argtypes = args
    return fn

find_window = bind(user, "FindWindowW", w.HWND, w.LPCWSTR, w.LPCWSTR)
get_menu = bind(user, "GetMenu", w.HMENU, w.HWND)
get_submenu = bind(user, "GetSubMenu", w.HMENU, w.HMENU, c.c_int)
get_menu_count = bind(user, "GetMenuItemCount", c.c_int, w.HMENU)
get_menu_text = bind(user, "GetMenuStringW", c.c_int, w.HMENU, w.UINT, w.LPWSTR, c.c_int, w.UINT)
post_message = bind(user, "PostMessageW", w.BOOL, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
visible = bind(user, "IsWindowVisible", w.BOOL, w.HWND)
send = bind(user, "SendMessageW", w.LPARAM, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
window_text = bind(user, "GetWindowTextW", c.c_int, w.HWND, w.LPWSTR, c.c_int)
client_rect = bind(user, "GetClientRect", w.BOOL, w.HWND, c.POINTER(w.RECT))
get_dc = bind(user, "GetDC", w.HDC, w.HWND)
release_dc = bind(user, "ReleaseDC", c.c_int, w.HWND, w.HDC)
select_object = bind(gdi, "SelectObject", w.HANDLE, w.HDC, w.HANDLE)
text_extent = bind(gdi, "GetTextExtentPoint32W", w.BOOL, w.HDC, w.LPCWSTR, c.c_int, c.POINTER(w.SIZE))
callback_type = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
enum_children = bind(user, "EnumChildWindows", w.BOOL, w.HWND, callback_type, w.LPARAM)
resource = Path("ShaderGlass/resource.h").read_text(encoding="utf-8")

def visible_later(find, process):
    for _ in range(150):
        if process.poll() is not None:
            raise RuntimeError(f"ShaderGlass exited with {process.returncode}")
        result = find()
        if result:
            return result
        time.sleep(.2)
    raise TimeoutError("Expected ShaderGlass window did not appear")

def items(menu):
    assert menu and get_menu_count(menu) >= 0
    result = {}
    for i in range(get_menu_count(menu)):
        text = c.create_unicode_buffer(512)
        get_menu_text(menu, i, text, len(text), 0x400)
        result[text.value.split("\t")[0].replace("&", "")] = get_submenu(menu, i)
    return result

def controls(window):
    result = {}
    @callback_type
    def visitor(child, _):
        label = c.create_unicode_buffer(512)
        send(child, 0x000D, len(label), c.addressof(label))
        if label.value and visible(child):
            result[label.value] = child
        return True
    enum_children(window, visitor, 0)
    return result

def open_window(command, cls, main, process, title=None):
    identifier = int(re.search(rf"^#define\s+{command}\s+(\d+)", resource, re.M)[1])
    assert post_message(main, 0x0111, identifier, 0), command
    return visible_later(lambda: (hwnd := find_window(cls, title)) and visible(hwnd) and hwnd, process)

def fits(child, value):
    rectangle, size = w.RECT(), w.SIZE()
    assert client_rect(child, c.byref(rectangle))
    dc = get_dc(child)
    assert dc
    font = send(child, 0x0031, 0, 0)  # WM_GETFONT
    previous = select_object(dc, font) if font else None
    try:
        assert text_extent(dc, value, len(value), c.byref(size))
        assert size.cx + 4 <= rectangle.right and size.cy <= rectangle.bottom, (
            value, "text bounds", (size.cx, size.cy), "control", (rectangle.right, rectangle.bottom)
        )
    finally:
        if previous:
            select_object(dc, previous)
        release_dc(child, dc)

def translated(text):
    return catalog[text][locale] if locale != "CN" else text

def require_labels(expected, actual, check_layout=False):
    for baselabel in expected:
        expected_label = translated(baselabel)
        label = next((s for s in actual if s.startswith(expected_label)), None)
        assert label, (expected_label, list(actual))
        if check_layout:
            fits(actual[label], label)

exe = Path(sys.argv[1]).resolve()
locale, catalog = sys.argv[2], load()
with subprocess.Popen([str(exe), "-paused"], cwd=exe.parent) as process:
    try:
        visible_later(lambda: find_window("SHADERBROWSER", None), process)
        main = visible_later(lambda: (hwnd := find_window("SHADERGLASS", None)) and get_menu(hwnd) and hwnd, process)
        sections = items(get_menu(main))
        require_labels(["处理", "输入", "输出", "着色器", "帮助"], sections)
        inp = items(sections[translated("输入")])
        require_labels(["桌面", "窗口", "设备", "像素大小"], inp)
        require_labels(["锁定当前区域"], items(inp[translated("桌面")]))
        require_labels(["下一个", "上一个", "按 DPI 缩放调整（"], items(inp[translated("像素大小")]))
        require_labels(["截屏…", "全屏", "宽高比校正"], items(sections[translated("输出")]))
        require_labels(["暂停/继续", "显示/隐藏菜单"], items(sections[translated("处理")]))
        require_labels(["参数…", "启用"], items(sections[translated("着色器")]))
        browser = open_window("ID_SHADER_BROWSE", "SHADERBROWSER", main, process)
        require_labels(["搜索：", "清空", "添加收藏", "取消收藏", "参数", "像素大小"], controls(browser))
        # Rerun against the visible layout; Chinese executable itself is unchanged.
        if locale != "CN":
            require_labels(["搜索：", "清空", "添加收藏", "取消收藏", "参数", "像素大小"], controls(browser), True)
        if folder := os.environ.get("SG_SCREENSHOT_DIR"):
            from capture_windows import save_window
            time.sleep(0.5)
            save_window(browser, Path(folder) / f"shaderglass-{locale.lower()}.png")
        params = open_window("IDM_SHADER_PARAMETERS", "SHADERPARAMS", main, process)
        title = c.create_unicode_buffer(512)
        window_text(params, title, len(title))
        require_labels(["着色器参数"], [title.value])
        require_labels(["关闭"], controls(params), locale != "CN")
        if locale != "CN":
            hotkey = open_window("ID_GLOBALHOTKEYS_FULLSCREEN", "#32770", main, process, translated("编辑快捷键"))
            require_labels(["确定", "取消", "全屏快捷键"], controls(hotkey), True)
        print(f"{locale}: verified live menus, browser, parameters and applicable control widths.")
    finally:
        process.terminate()
