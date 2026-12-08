from __future__ import annotations

import json
import os
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

from core.skin_presets import DEFAULT_SKIN_KEY
from utils.i18n import DEFAULT_LANGUAGE, LANGUAGES, tr


@dataclass
class Settings:
    skin: str = DEFAULT_SKIN_KEY
    voice: bool = False
    volume: int = 55
    language: str = DEFAULT_LANGUAGE


def load(path: Path) -> Settings:
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return Settings()
    if not isinstance(config, dict):
        raise ValueError(tr("便携配置必须是 JSON 对象。"))
    defaults = Settings()
    volume = config.get("volume", defaults.volume)
    voice = config.get("voice", defaults.voice)
    skin = config.get("skin", defaults.skin)
    language = config.get("language")
    return Settings(
        skin if isinstance(skin, str) else defaults.skin,
        voice if isinstance(voice, bool) else defaults.voice,
        min(100, max(0, volume)) if type(volume) is int else defaults.volume,
        language if isinstance(language, str) and language in LANGUAGES else defaults.language,
    )


def save(path: Path, settings: Settings) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=path.parent, prefix=".settings-", delete=False
        ) as stream:
            temporary = Path(stream.name)
            json.dump(asdict(settings), stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
