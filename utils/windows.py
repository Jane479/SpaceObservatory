from __future__ import annotations

import ctypes
import os
import subprocess
import sys
import uuid
from contextlib import contextmanager
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path
from utils.i18n import tr


def known_folder(folder_id: str, fallback: Path) -> Path:
    if os.name != "nt":
        return fallback
    identifier = (ctypes.c_ubyte * 16).from_buffer_copy(uuid.UUID(folder_id).bytes_le)
    result = ctypes.c_wchar_p()
    shell = ctypes.windll.shell32
    code = shell.SHGetKnownFolderPath(ctypes.byref(identifier), 0x4000, None, ctypes.byref(result))
    try:
        return Path(result.value) if code == 0 and result.value else fallback
    finally:
        ctypes.windll.ole32.CoTaskMemFree(result)


def is_admin() -> bool:
    return os.name == "nt" and bool(ctypes.windll.shell32.IsUserAnAdmin())


def system_tool(name: str) -> Path:
    root = Path(os.environ.get("SystemRoot", "C:/Windows"))
    return root / "System32" / name


def restart_elevated() -> None:
    if os.name != "nt":
        raise OSError(tr("此操作仅支持 Windows。"))
    args = sys.argv[1:] if getattr(sys, "frozen", False) else sys.argv
    execute = ctypes.windll.shell32.ShellExecuteW
    execute.argtypes = [
        wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPCWSTR,
        wintypes.LPCWSTR, ctypes.c_int,
    ]
    execute.restype = ctypes.c_ssize_t
    result = execute(None, "runas", sys.executable, subprocess.list2cmdline(args), None, 1)
    if result <= 32:
        raise OSError(tr("未能启动管理员实例，提权可能已取消。"))


def reveal(path: Path) -> None:
    if not path.exists():
        raise FileNotFoundError(path)
    explorer = Path(os.environ.get("SystemRoot", "C:/Windows")) / "explorer.exe"
    subprocess.Popen([str(explorer), f"/select,{path}"])


@contextmanager
def pin_directories(directories: list[Path]):
    """Keep the supplied Windows directories from being renamed during a path operation."""
    if os.name != "nt":
        yield
        return
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateFileW
    create.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
        wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
    ]
    create.restype = wintypes.HANDLE
    close = kernel.CloseHandle
    close.argtypes = [wintypes.HANDLE]
    close.restype = wintypes.BOOL
    invalid = ctypes.c_void_p(-1).value
    handles = []
    try:
        for directory in directories:
            flags = 0x02000000 | 0x00200000  # backup semantics, open the reparse point itself
            handle = create(str(directory), 0, 3, None, 3, flags, None)
            if handle == invalid:
                raise ctypes.WinError(ctypes.get_last_error())
            handles.append(handle)
        yield
    finally:
        for handle in reversed(handles):
            close(handle)


@dataclass(frozen=True)
class RecycleBinState:
    bytes: int
    items: int


class _RecycleQuery(ctypes.Structure):
    _fields_ = [
        ("size", wintypes.DWORD), ("bytes", ctypes.c_int64), ("items", ctypes.c_int64),
    ]


def recycle_bin_info(drive: Path) -> RecycleBinState:
    info = _RecycleQuery()
    info.size = ctypes.sizeof(info)
    call = ctypes.windll.shell32.SHQueryRecycleBinW
    call.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(_RecycleQuery)]
    call.restype = wintypes.LONG
    result = call(str(drive), ctypes.byref(info))
    if result != 0:
        raise OSError(tr("读取回收站失败（0x{0:08x}）。", result & 4294967295))
    return RecycleBinState(info.bytes, info.items)


def empty_recycle_bin(drive: Path) -> None:
    call = ctypes.windll.shell32.SHEmptyRecycleBinW
    call.argtypes = [wintypes.HWND, wintypes.LPCWSTR, wintypes.DWORD]
    call.restype = wintypes.LONG
    result = call(None, str(drive), 1 | 2 | 4)
    if result != 0:
        raise OSError(tr("清空回收站失败（0x{0:08x}）。", result & 4294967295))


def require_fixed_ntfs(drive: Path) -> None:
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    drive_type = kernel.GetDriveTypeW
    drive_type.argtypes = [wintypes.LPCWSTR]
    drive_type.restype = wintypes.UINT
    if drive_type(str(drive)) != 3:
        raise OSError(tr("{0} 必须是可用的本地固定磁盘。", drive))
    filesystem = ctypes.create_unicode_buffer(32)
    volume = kernel.GetVolumeInformationW
    volume.argtypes = [
        wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD), ctypes.POINTER(wintypes.DWORD),
        ctypes.POINTER(wintypes.DWORD), wintypes.LPWSTR, wintypes.DWORD,
    ]
    volume.restype = wintypes.BOOL
    if not volume(str(drive), None, 0, None, None, None, filesystem, len(filesystem)):
        raise ctypes.WinError(ctypes.get_last_error())
    if filesystem.value.casefold() != "ntfs":
        raise OSError(tr("{0} 需要使用 NTFS 才能迁移目录。", drive))


def check_migration_file(path: Path) -> None:
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateFileW
    create.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
        wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
    ]
    create.restype = wintypes.HANDLE
    handle = create(str(path), 0x80000000, 1, None, 3, 0x00200000, None)
    if handle == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    close = kernel.CloseHandle
    close.argtypes = [wintypes.HANDLE]
    close.restype = wintypes.BOOL
    close(handle)


class _StreamData(ctypes.Structure):
    _fields_ = [("size", ctypes.c_int64), ("name", ctypes.c_wchar * 296)]


def named_streams(path: Path) -> tuple[tuple[str, int], ...]:
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    data = _StreamData()
    first = kernel.FindFirstStreamW
    first.argtypes = [wintypes.LPCWSTR, ctypes.c_int, ctypes.POINTER(_StreamData), wintypes.DWORD]
    first.restype = wintypes.HANDLE
    following = kernel.FindNextStreamW
    following.argtypes = [wintypes.HANDLE, ctypes.POINTER(_StreamData)]
    following.restype = wintypes.BOOL
    close = kernel.FindClose
    close.argtypes = [wintypes.HANDLE]
    close.restype = wintypes.BOOL
    handle = first(str(path), 0, ctypes.byref(data), 0)
    if handle == ctypes.c_void_p(-1).value:
        error = ctypes.get_last_error()
        if error == 38:
            return ()
        raise ctypes.WinError(error)
    streams = []
    try:
        while True:
            if data.name != "::$DATA":
                streams.append((data.name, data.size))
            if not following(handle, ctypes.byref(data)):
                error = ctypes.get_last_error()
                if error != 38:
                    raise ctypes.WinError(error)
                break
    finally:
        close(handle)
    return tuple(sorted(streams))
