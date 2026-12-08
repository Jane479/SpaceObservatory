from __future__ import annotations

import json
import os
import re
import unicodedata
import uuid
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from random import choice

from core.mascot import Mood
from core.protection import DEVICE_NAMES, is_link, plain_path
from core.skin_english import PRESET_TEXT, preset_lines
from core.skin_presets import PRESETS, PRESET_FOLDERS, RETIRED_SKIN_FOLDERS
from utils.paths import AppPaths
from utils.i18n import current_language, tr


IMAGE_TYPES = {".svg", ".png", ".gif", ".apng", ".webp"}
IMPORT_IMAGE_TYPES = {".png", ".gif"}
VOICE_TYPES = {".wav", ".mp3"}
MAX_ASSET_BYTES = 16 * 1024 ** 2
COLOR = re.compile(r"#[\da-fA-F]{6}")


@dataclass(frozen=True)
class Pose:
    image: str
    blink: str | None
    voice: str | None
    lines: tuple[str, ...]
    lines_en: tuple[str, ...] = ()


@dataclass(frozen=True)
class Skin:
    key: str
    name: str
    author: str
    accent: str
    folder: Path
    states: dict[Mood, Pose]

    @property
    def display_name(self) -> str:
        if current_language() != "en" or self.key not in PRESET_TEXT:
            return self.name
        translated = PRESET_TEXT[self.key][0]
        return f"{translated}-inspired" if self.name.endswith("风格") else translated

    def english_lines(self, mood: Mood) -> tuple[str, ...]:
        return self.states[mood].lines_en or preset_lines(self.key, mood)

    def line_for(self, mood: Mood) -> str:
        if current_language() == "en":
            return choice(self.english_lines(mood) or self.states[mood].lines)
        return choice(self.states[mood].lines)

    def asset(self, name: str) -> Path:
        path = (self.folder / name).resolve(strict=True)
        if not path.is_relative_to(self.folder) or not path.is_file():
            raise ValueError(tr("皮肤资源必须位于当前皮肤目录内。"))
        if path.stat().st_size > MAX_ASSET_BYTES:
            raise ValueError(tr("单个皮肤资源超过 16 MiB。"))
        return path


def _asset_name(value, extensions: set[str], optional: bool = False) -> str | None:
    if optional and value is None:
        return None
    if not isinstance(value, str) or "\\" in value or ":" in value:
        raise ValueError(tr("皮肤资源路径必须是相对于 skin.json 的文件路径。"))
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or path.suffix.lower() not in extensions:
        raise ValueError(tr("皮肤资源路径或文件格式无效。"))
    return value


def _dialogue(value, mood: Mood) -> tuple[str, ...]:
    if not isinstance(value, list) or not 1 <= len(value) <= 30 or not all(
        isinstance(line, str) and 0 < len(line.strip()) <= 180 for line in value
    ):
        raise ValueError(tr("状态 {0} 的台词格式无效。", mood.value))
    return tuple(value)


def load_skin(folder: Path, key: str, *, manifest_name: str = "skin.json") -> Skin:
    root = folder.resolve(strict=True)
    manifest = (root / manifest_name).resolve(strict=True)
    if not manifest.is_relative_to(root) or manifest.stat().st_size > 128 * 1024:
        raise ValueError(tr("皮肤清单位置或大小无效。"))
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(tr("skin.json 必须是 JSON 对象。"))
    name, author, accent = (data.get(field) for field in ("name", "author", "accent"))
    if not all(isinstance(x, str) and 0 < len(x.strip()) <= 60 for x in (name, author)):
        raise ValueError(tr("皮肤需要有效的名称与作者。"))
    if not isinstance(accent, str) or not COLOR.fullmatch(accent):
        raise ValueError(tr("主题色须为六位十六进制颜色。"))
    states = data.get("states")
    if not isinstance(states, dict):
        raise ValueError(tr("皮肤必须声明五种表情。"))
    poses = {}
    for mood in Mood:
        entry = states.get(mood.value)
        if not isinstance(entry, dict):
            raise ValueError(tr("缺少皮肤状态 {0}。", mood.value))
        lines_en = _dialogue(entry["lines_en"], mood) if "lines_en" in entry else ()
        poses[mood] = Pose(
            _asset_name(entry.get("image"), IMAGE_TYPES),
            _asset_name(entry.get("blink"), IMAGE_TYPES, optional=True),
            _asset_name(entry.get("voice"), VOICE_TYPES, optional=True),
            _dialogue(entry.get("lines"), mood),
            lines_en,
        )
    skin = Skin(key, name.strip(), author.strip(), accent, root, poses)
    for pose in poses.values():
        skin.asset(pose.image)
        if pose.blink:
            skin.asset(pose.blink)
    return skin


def discover(paths: AppPaths) -> tuple[dict[str, Skin], tuple[str, ...]]:
    skins = {}
    errors = []
    for preset in PRESETS:
        folder, key = preset.folder, preset.key
        bundled = paths.bundled_skins / folder
        external = paths.external_skins / folder
        if external != bundled and external.exists():
            try:
                if not external.resolve(strict=True).is_relative_to(paths.external_skins.resolve()):
                    raise ValueError(tr("皮肤目录超出便携资源目录。"))
                skins[key] = load_skin(external, key)
                continue
            except (OSError, ValueError) as error:
                errors.append(f"{folder} · {error}")
        skins[key] = load_skin(bundled, key)
    if paths.external_skins.is_dir():
        for child in sorted(paths.external_skins.iterdir()):
            if child.name.casefold() in PRESET_FOLDERS or child.name.casefold() in RETIRED_SKIN_FOLDERS or not child.is_dir():
                continue
            try:
                if not child.resolve().is_relative_to(paths.external_skins.resolve()):
                    raise ValueError(tr("皮肤目录超出便携资源目录。"))
                key = "external:" + child.name
                skins[key] = load_skin(child, key)
            except (OSError, ValueError) as error:
                errors.append(f"{child.name} · {error}")
    return skins, tuple(errors)


@dataclass(frozen=True)
class PoseImport:
    image: Path | None = None
    voice: Path | None = None
    mute: bool = False


def _custom_name(value: str) -> str:
    name = unicodedata.normalize("NFC", value.strip())
    if (not name or len(name) > 60 or name.endswith(".") or name.startswith(".")
            or any(char in '<>:"/\\|?*' or ord(char) < 32 for char in name)
            or name.partition(".")[0].rstrip().casefold() in DEVICE_NAMES
            or name.casefold() in PRESET_FOLDERS or name.casefold() in RETIRED_SKIN_FOLDERS):
        raise ValueError(tr("请填写有效的自定义皮肤名称，避免路径符号、系统保留名和内置目录名。"))
    return name


def _media_file(path: Path, extensions: set[str], *, check_header: bool) -> tuple[str, bytes]:
    extension = path.suffix.casefold()
    if extension not in extensions:
        raise ValueError(tr("不支持的皮肤文件格式：{0}", path.name))
    resolved = path.resolve(strict=True)
    if resolved.anchor.startswith("\\\\") or not resolved.is_file():
        raise ValueError(tr("请选择本地文件：{0}", path.name))
    with resolved.open("rb") as source:
        data = source.read(MAX_ASSET_BYTES + 1)
    if not data or len(data) > MAX_ASSET_BYTES:
        raise ValueError(tr("皮肤文件为空或超过 16 MiB：{0}", path.name))
    if check_header:
        valid = {
            ".png": data.startswith(b"\x89PNG\r\n\x1a\n"),
            ".gif": data.startswith((b"GIF87a", b"GIF89a")),
            ".wav": data.startswith(b"RIFF") and data[8:12] == b"WAVE",
            ".mp3": data.startswith(b"ID3") or (len(data) > 1 and data[0] == 0xFF and data[1] & 0xE0 == 0xE0),
        }
        if not valid[extension]:
            raise ValueError(tr("皮肤文件内容与扩展名不符：{0}", path.name))
        if extension in IMPORT_IMAGE_TYPES:
            from PySide6.QtCore import QBuffer, QIODevice, QSize, Qt
            from PySide6.QtGui import QImageReader

            buffer = QBuffer()
            buffer.setData(data)
            buffer.open(QIODevice.OpenModeFlag.ReadOnly)
            reader = QImageReader(buffer, extension[1:].encode("ascii"))
            size = reader.size()
            if not size.isValid() or max(size.width(), size.height()) > 8192:
                raise ValueError(tr("立绘尺寸无效或超过 8192 像素：{0}", path.name))
            reader.setScaledSize(size.scaled(QSize(128, 128), Qt.AspectRatioMode.KeepAspectRatio))
            if reader.read().isNull():
                raise ValueError(tr("无法读取立绘：{0}", path.name))
    return extension, data


def save_custom_skin(
    paths: AppPaths, source: Skin, name: str, accent: str, changes: dict[Mood, PoseImport],
) -> Skin:
    name = _custom_name(name)
    if not COLOR.fullmatch(accent):
        raise ValueError(tr("主题色须为六位十六进制颜色。"))
    root = paths.external_skins
    editing = (
        source.key.startswith("external:") and source.name == name
        and source.folder.parent == root.resolve()
    )
    target = source.folder if editing else root / name
    if not editing and os.path.lexists(target):
        raise FileExistsError(tr("同名皮肤已存在。请选择它进行编辑，或填写新名称：{0}", name))

    token = uuid.uuid4().hex
    media = f"media-{token}"
    files: dict[str, bytes] = {}

    def asset(slot: str, selected: Path | None, inherited: str | None,
              extensions: set[str], import_extensions: set[str]) -> str | None:
        if selected is None and inherited is None:
            return None
        if selected is None and editing:
            return inherited
        path = selected if selected is not None else source.asset(inherited)
        extension, data = _media_file(path, import_extensions if selected else extensions,
                                      check_header=selected is not None)
        relative = f"{media}/{slot}{extension}"
        files[relative] = data
        return relative

    states = {}
    for mood, pose in source.states.items():
        change = changes.get(mood, PoseImport())
        slot = mood.value
        if change.mute and change.voice:
            raise ValueError(tr("{0} 不能同时设置新语音和移除语音。", slot))
        states[slot] = {
            "image": asset(slot, change.image, pose.image, IMAGE_TYPES, IMPORT_IMAGE_TYPES),
            "blink": asset(f"{slot}-blink", None, pose.blink, IMAGE_TYPES, IMPORT_IMAGE_TYPES)
            if change.image is None else None,
            "voice": None if change.mute else asset(f"{slot}-voice", change.voice, pose.voice,
                                                   VOICE_TYPES, VOICE_TYPES),
            "lines": pose.lines,
        }
        if english := source.english_lines(mood):
            states[slot]["lines_en"] = english
    key = f"external:{target.name}"
    author = source.author if editing else "本地导入"
    manifest = json.dumps({"name": name, "author": author, "accent": accent.upper(), "states": states},
                          ensure_ascii=False, indent=2) + "\n"

    for directory in (paths.home, root.parent, root):
        directory.mkdir(exist_ok=True)
        plain_path(directory)
    if editing:
        plain_path(target)
        if is_link((target / "skin.json").lstat()):
            raise ValueError(tr("皮肤清单不能是文件联接。"))
    else:
        target.mkdir()

    staged = target / f".skin-{token}.json"
    written = []
    media_created = False
    try:
        if files:
            (target / media).mkdir()
            media_created = True
        for relative, data in files.items():
            path = target / relative
            with path.open("xb") as stream:
                written.append(path)
                stream.write(data)
        with staged.open("x", encoding="utf-8") as stream:
            stream.write(manifest)
        skin = load_skin(target, key, manifest_name=staged.name)
        if editing:
            staged.replace(target / "skin.json")
        else:
            staged.rename(target / "skin.json")
        return skin
    except Exception:
        staged.unlink(missing_ok=True)
        for path in written:
            path.unlink(missing_ok=True)
        if media_created:
            (target / media).rmdir()
        if not editing:
            target.rmdir()
        raise
