"""Capture the real Win32 browser window, rejecting blank or invalid frames."""
from ctypes import byref, create_string_buffer, sizeof, c_int, c_uint32, WinDLL, Structure
from ctypes import wintypes as w
from pathlib import Path
import struct
import zlib

def setup(dll, name, restype, *argtypes):
    fn = getattr(dll, name)
    fn.restype = restype
    fn.argtypes = argtypes
    return fn

class BitmapInfoHeader(Structure):
    _fields_ = [
        ("size", c_uint32), ("width", c_int), ("height", c_int),
        ("planes", w.WORD), ("bits", w.WORD), ("compression", c_uint32),
        ("byte_count", c_uint32), ("x_resolution", c_int), ("y_resolution", c_int),
        ("color_count", c_uint32), ("important_color_count", c_uint32),
    ]

def save_window(hwnd, filename):
    u = WinDLL("user32", use_last_error=True)
    g = WinDLL("gdi32", use_last_error=True)
    rect, get_rect = w.RECT(), setup(u, "GetWindowRect", w.BOOL, w.HWND, w.LPRECT)
    assert get_rect(hwnd, byref(rect))
    width, height = rect.right - rect.left, rect.bottom - rect.top
    assert 100 < width <= 2500 and 100 < height <= 2500, (width, height)
    device = setup(u, "GetDC", w.HDC, w.HWND)(hwnd)
    assert device
    memory = setup(g, "CreateCompatibleDC", w.HDC, w.HDC)(device)
    assert memory
    bitmap = setup(g, "CreateCompatibleBitmap", w.HANDLE, w.HDC, c_int, c_int)(device, width, height)
    assert bitmap
    select = setup(g, "SelectObject", w.HANDLE, w.HDC, w.HANDLE)
    previous = select(memory, bitmap)
    try:
        assert setup(u, "PrintWindow", w.BOOL, w.HWND, w.HDC, w.UINT)(hwnd, memory, 2)
        select(memory, previous)
        data = create_string_buffer(width * height * 4)
        info = BitmapInfoHeader(size=sizeof(BitmapInfoHeader), width=width, height=-height, planes=1, bits=32)
        assert setup(g, "GetDIBits", c_int, w.HDC, w.HANDLE, w.UINT, w.UINT, w.LPVOID, w.LPVOID, w.UINT)(
            memory, bitmap, 0, height, data, byref(info), 0
        ) == height
    finally:
        select(memory, previous)
        setup(g, "DeleteObject", w.BOOL, w.HANDLE)(bitmap)
        setup(g, "DeleteDC", w.BOOL, w.HDC)(memory)
        setup(u, "ReleaseDC", c_int, w.HWND, w.HDC)(hwnd, device)
    bgra = data.raw
    palette = {bgra[i:i+3] for i in range(0, len(bgra), 4)}
    assert len(palette) > 64, f"Blank/unrendered frame ({len(palette)} colors)"
    pixels = bytearray(width * height * 3)
    pixels[0::3], pixels[1::3], pixels[2::3] = bgra[2::4], bgra[1::4], bgra[0::4]
    stride = width * 3
    lines = b"".join(b"\0" + bytes(pixels[i:i+stride]) for i in range(0, len(pixels), stride))
    def chunk(kind, payload):
        return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", zlib.crc32(kind + payload))
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(lines, 9)) + chunk(b"IEND", b"")
    Path(filename).write_bytes(png)
    print(f"Captured verified nonblank Win32 browser {width}×{height}: {filename}")
