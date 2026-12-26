"""Stage an explicitly authored localization for a clean ShaderGlass checkout."""
from __future__ import annotations
import argparse
import csv
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LANGUAGES = dict(TW="繁體中文", JP="日本語", KR="한국어", RU="Русский",
                 FR="Français", DE="Deutsch", ES="Español", BR="Português-Brasil",
                 TR="Türkçe")
LITERAL = re.compile(r'"((?:\\.|[^"\\\n])*)"')
CJK = re.compile(r"[\u4e00-\u9fff]")
SUFFIXES = re.compile(r"((?:\\[trn].*)|(?:\(&[A-Z]\)))$")
EXTRA = {
    "ShaderWindow.cpp": (
    ),
    "CaptureLib.cpp": (
        "Unable to load CaptureLib", "Invalid CaptureLib interface", "Unsupported CaptureLib version",
        "Failed to initialize CaptureLib", "Unable to start CaptureLib",
    ),
    "DeviceCapture.cpp": (
        "Unable to initialize Media Foundation Capture", "Stream not selected", "Device format not found",
    ),
    "ShaderGlass.cpp": ("Unable to create framebuffer",),
    "Shader.cpp": ("Unknown format ", "This shouldn't happen"),
}

def valid(file: str, val: str) -> bool:
    return bool(CJK.search(val) or val in EXTRA.get(file, ()))

def transform(data: str, name: str, visit):
    out = []
    for line in data.splitlines(keepends=True):
        if line.lstrip().startswith("//"):
            out.append(line)
            continue
        def sub(match):
            literal = match[1]
            # INI multi-string OR diagnostic paragraphs omit separators from the catalog.
            parts = re.split(r"(\\0|\\r\\n\\r\\n)", literal)
            for i in range(0, len(parts), 2):
                part = parts[i]
                suffix = SUFFIXES.search(part)
                body = part[:suffix.start()] if suffix else part
                if body and valid(name, body):
                    parts[i] = visit(body) + (suffix[1] if suffix else "")
            return '"' + "".join(parts) + '"'
        out.append(LITERAL.sub(sub, line))
    return "".join(out)

def source():
    folder = ROOT / "ShaderGlass"
    files = [folder / "ShaderGlass.rc", *sorted(folder.glob("*.cpp")), folder / "Options.h"]
    for path in files:
        encoding = "utf-16" if path.suffix == ".rc" else "utf-8-sig"
        yield path, encoding, path.read_bytes().decode(encoding)

def keys() -> dict[str, set[str]]:
    result = {}
    for path, _, data in source():
        def visit(key):
            result.setdefault(key, set()).add(path.name)
            return key
        transform(data, path.name, visit)
    return result

def load():
    with (HERE / "ui.tsv").open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        assert reader.fieldnames == ["source", *LANGUAGES], reader.fieldnames
        result = {}
        for row in reader:
            key = row.pop("source")
            assert key not in result and None not in row, row
            result[key] = row
    return result

def check(strings, required):
    assert set(strings) == set(required), f"Missing: {set(required)-set(strings)}; stale: {set(strings)-set(required)}"
    for key, row in strings.items():
        for lang, value in row.items():
            assert value and value != key or (lang in ("TW", "JP") and value == key), (lang, key)
            assert value is not None and not any(c in value for c in ('"', '\\', '\t', '\r', '\n', '\x00', '\ufffd')), (lang, key)
            assert re.findall(r'%[a-zA-Z]+', value) == re.findall(r'%[a-zA-Z]+', key), (lang, key)
            assert re.findall(r'\*\.[a-z*]+', value) == re.findall(r'\*\.[a-z*]+', key), (lang, key)

def stage(lang, strings):
    if lang == "CN":
        return
    for path, encoding, data in source():
        localized = transform(data, path.name, lambda key: strings[key][lang])
        if path.name == "ShaderWindow.cpp" and lang not in ("TW", "JP"):
            localized = localized.replace('L"%）"', 'L"%)"')
        if path.name == "ParamsWindow.cpp" and lang not in ("TW", "JP"):
            localized = localized.replace('L"："', 'L": "')
        if path.name == "ShaderWindow.cpp":
            # C++ diagnostics are authored as UTF-8; don't decode them with the active Windows code page.
            localized = localized.replace("convertCharArrayToLPCWSTR(ex.what())", "Utf8ToWide(ex.what()).c_str()")
        if path.name == "ShaderGlass.rc":
            # Leave room for long hotkey action names and the custom-aspect prompt.
            localized = localized.replace("DIALOGEX 0, 0, 127, 62", "DIALOGEX 0, 0, 260, 62")
            localized = localized.replace("7,24,113,14", "7,24,246,14").replace("7,7,113,12", "7,7,246,12")
            localized = localized.replace("DIALOGEX 0, 0, 323, 30", "DIALOGEX 0, 0, 420, 34")
            localized = localized.replace("207,7,50,16", "300,7,52,16").replace("266,7,50,16", "360,7,52,16")
            localized = localized.replace("147,7,49,16", "240,7,49,16").replace("7,8,135,8", "7,8,220,16")
        if path.name == "BrowserWindow.cpp":
            localized = localized.replace("WINDOW_WIDTH  = 450", "WINDOW_WIDTH  = 600")
            localized = localized.replace("BUTTON_WIDTH  = 140", "BUTTON_WIDTH  = 180")
            localized = localized.replace("STATIC_WIDTH  =  80", "STATIC_WIDTH  = 170").replace("STATIC_WIDTH  = 80", "STATIC_WIDTH  = 170")
            localized = localized.replace("SEARCH_WIDTH  = 60", "SEARCH_WIDTH  = 124")
        if path.name == "ParamsWindow.cpp":
            # Preserve plugin parameter descriptions exactly rather than apply Chinese word substitution.
            localized = localized.replace("LocalizeShaderParam(", "(")
        if localized != data:
            path.write_bytes(localized.encode(encoding))
    print(f"{lang}: {len(strings)} UI labels staged; identifiers and shader content untouched.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--inventory", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--stage", choices=["CN", *LANGUAGES])
    args = parser.parse_args()
    required = keys()
    if args.inventory:
        for i, (key, locations) in enumerate(required.items(), 1):
            print(f"{i:03}\t{key}\t{','.join(sorted(locations))}")
    if args.check or args.stage:
        strings = load()
        check(strings, required)
        print(f"{len(strings)} unique strings × {len(LANGUAGES)} languages verified")
        if args.stage:
            stage(args.stage, strings)
