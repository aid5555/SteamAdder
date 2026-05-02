"""
Binary VDF read/write + Steam shortcuts management.
shortcuts.vdf uses the binary KeyValues format (not text VDF).
"""

import os
import struct
import binascii
import shutil
from pathlib import Path


# ---------------------------------------------------------------------------
# Steam path helpers
# ---------------------------------------------------------------------------

def _steam_userdata() -> Path:
    candidates = [
        Path.home() / ".steam" / "steam" / "userdata",
        Path.home() / ".local" / "share" / "Steam" / "userdata",
    ]
    for p in candidates:
        if p.exists():
            return p
    raise FileNotFoundError("Steam userdata directory not found")


def _shortcuts_path() -> Path:
    userdata = _steam_userdata()
    for user_dir in userdata.iterdir():
        if user_dir.is_dir() and user_dir.name.isdigit():
            cfg = user_dir / "config"
            cfg.mkdir(parents=True, exist_ok=True)
            return cfg / "shortcuts.vdf"
    raise FileNotFoundError("No Steam user directory found")


# ---------------------------------------------------------------------------
# Binary VDF parser
# ---------------------------------------------------------------------------

def _read_cstr(data: bytes, pos: int):
    end = data.index(b'\x00', pos)
    return data[pos:end].decode('utf-8', errors='replace'), end + 1


def _parse_object(data: bytes, pos: int):
    obj: dict = {}
    while pos < len(data):
        dtype = data[pos]
        pos += 1

        if dtype == 0x08:   # end-of-object
            break

        key, pos = _read_cstr(data, pos)

        if dtype == 0x00:   # nested object
            pos, val = _parse_object(data, pos)
        elif dtype == 0x01: # string
            val, pos = _read_cstr(data, pos)
        elif dtype == 0x02: # int32
            val = struct.unpack_from('<i', data, pos)[0]
            pos += 4
        elif dtype == 0x07: # uint64
            val = struct.unpack_from('<Q', data, pos)[0]
            pos += 8
        elif dtype == 0x04: # color (uint32)
            val = struct.unpack_from('<I', data, pos)[0]
            pos += 4
        else:
            break  # unknown type; stop parsing

        obj[key] = val

    return pos, obj


# ---------------------------------------------------------------------------
# Binary VDF writer
# ---------------------------------------------------------------------------

def _cstr(s: str) -> bytes:
    return s.encode('utf-8') + b'\x00'


def _write_object(obj: dict) -> bytes:
    buf = bytearray()
    for key, val in obj.items():
        kb = _cstr(key)
        if isinstance(val, dict):
            buf += bytes([0x00]) + kb + _write_object(val)
        elif isinstance(val, str):
            buf += bytes([0x01]) + kb + _cstr(val)
        elif isinstance(val, int):
            if -0x80000000 <= val <= 0x7FFFFFFF:
                buf += bytes([0x02]) + kb + struct.pack('<i', val)
            else:
                # Store as int32 clamped (appid is 32-bit)
                clamped = val & 0xFFFFFFFF
                if clamped >= 0x80000000:
                    clamped -= 0x100000000
                buf += bytes([0x02]) + kb + struct.pack('<i', clamped)
    buf += bytes([0x08])
    return bytes(buf)


# ---------------------------------------------------------------------------
# Load / save shortcuts.vdf
# ---------------------------------------------------------------------------

def _load() -> dict:
    path = _shortcuts_path()
    if not path.exists():
        return {"shortcuts": {}}
    with open(path, 'rb') as f:
        data = f.read()
    if not data:
        return {"shortcuts": {}}
    _, root = _parse_object(data, 0)
    return root


def _save(root: dict):
    path = _shortcuts_path()
    if path.exists():
        shutil.copy2(path, str(path) + ".bak")
    with open(path, 'wb') as f:
        f.write(_write_object(root))


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def _compute_appid(exe: str, name: str) -> int:
    crc = binascii.crc32((exe + name).encode('utf-8')) & 0xFFFFFFFF
    appid = crc | 0x80000000
    if appid >= 0x80000000:
        appid -= 0x100000000  # convert to signed int32
    return appid


def list_shortcuts() -> list:
    root = _load()
    shorts = root.get("shortcuts", root.get("Shortcuts", {}))
    result = []
    for idx, entry in shorts.items():
        result.append({
            "id": str(idx),
            "name": entry.get("AppName", entry.get("appname", "")),
            "exe": entry.get("Exe", entry.get("exe", "")),
        })
    return result


def add_shortcut(name: str, exe: str, start_dir: str = "", launch_options: str = "") -> int:
    if not start_dir:
        start_dir = str(Path(exe.strip('"')).parent)

    root = _load()
    if "shortcuts" not in root:
        root["shortcuts"] = {}

    shorts = root["shortcuts"]
    indices = [int(k) for k in shorts if k.isdigit()]
    next_idx = (max(indices) + 1) if indices else 0

    shorts[str(next_idx)] = {
        "appid": _compute_appid(exe, name),
        "AppName": name,
        "Exe": exe,
        "StartDir": start_dir,
        "icon": "",
        "ShortcutPath": "",
        "LaunchOptions": launch_options,
        "IsHidden": 0,
        "AllowDesktopConfig": 1,
        "AllowOverlay": 1,
        "OpenVR": 0,
        "Devkit": 0,
        "DevkitGameID": "",
        "DevkitOverrideAppID": 0,
        "LastPlayTime": 0,
        "FlatpakAppID": "",
        "tags": {},
    }

    _save(root)
    return next_idx


def remove_shortcut(shortcut_id: str) -> bool:
    root = _load()
    shorts = root.get("shortcuts", {})

    if shortcut_id not in shorts:
        return False

    del shorts[shortcut_id]

    # Re-index to keep keys sequential
    ordered = sorted(((k, v) for k, v in shorts.items()), key=lambda x: int(x[0]) if x[0].isdigit() else 0)
    root["shortcuts"] = {str(i): v for i, (_, v) in enumerate(ordered)}

    _save(root)
    return True


def list_directory(path: str) -> dict:
    try:
        p = Path(path)
        if not p.is_dir():
            p = p.parent

        dirs, files = [], []
        for item in sorted(p.iterdir(), key=lambda x: x.name.lower()):
            try:
                entry = {"name": item.name, "path": str(item), "is_dir": item.is_dir()}
                (dirs if item.is_dir() else files).append(entry)
            except PermissionError:
                continue

        return {"current": str(p), "entries": dirs + files}
    except Exception as exc:
        return {"current": str(path), "entries": [], "error": str(exc)}
