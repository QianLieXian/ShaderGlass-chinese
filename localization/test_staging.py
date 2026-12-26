"""Preflight locale data without modifying the checked-out Windows sources."""
from pathlib import Path
import shutil
import re
import tempfile
import build_locale as app

expected = app.keys()
catalog = app.load()
app.check(catalog, expected)
inputs = tuple(app.source())
snapshot = {p: p.read_bytes() for p, _, _ in inputs}
labels = {
    "ShaderGlass.rc": ("处理", "选择着色器", "着色器参数"),
    "ShaderWindow.cpp": ("全屏快捷键", "选择桌面或窗口…", "按 DPI 缩放调整（"),
    "BrowserWindow.cpp": ("搜索：", "参数（%zu）", "像素大小"),
}
with tempfile.TemporaryDirectory() as temp:
    app.ROOT = Path(temp)
    (app.ROOT / "ShaderGlass").mkdir()
    for locale in ["CN", *app.LANGUAGES]:
        for path, _, _ in inputs:
            shutil.copyfile(path, app.ROOT / "ShaderGlass" / path.name)
        app.stage(locale, catalog)
        for path, encoding, previous in inputs:
            staged = (app.ROOT / "ShaderGlass" / path.name).read_bytes()
            text = staged.decode(encoding)
            if locale == "CN":
                assert staged == snapshot[path], path
                continue
            for key in labels.get(path.name, ()):
                assert catalog[key][locale] in text, (path, locale, key)
            # Menu/control IDs, paths and registry names are not localization keys.
            if path.name == "ShaderGlass.rc":
                expr = r"\b(?:ID[MBDCRS]_[A-Z0-9_]+|ID_[A-Z0-9_]+|IDOK|IDCANCEL)\b"
                assert re.findall(expr, previous) == re.findall(expr, text), locale
                assert 'VALUE "ProductVersion", "1.3.2"' in text
                assert staged.startswith(b"\xff\xfe"), locale
            if path.name == "ShaderWindow.cpp":
                for original in ("Fullscreen Key", "Screenshot Key", "Pause Key", "Cursor Key", "Active Key", "Menu Key",
                                 "Keep Awake", "Remember Position", "Allow Tearing", "-paused", "*.slangp;*.slang"):
                    assert previous.count(original) == text.count(original), (locale, original)
    assert all(path.read_bytes() == before for path, before in snapshot.items()), "Original sources changed"
print(f"Two static checks passed: {len(expected)} exact keys and re-staging {len(app.LANGUAGES) + 1} languages.")
