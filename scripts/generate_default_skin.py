"""Generate the original default artwork and notification tones without external assets."""

import io
import json
import math
import struct
import sys
import wave
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(PROJECT))

from core.mascot import Mood
from core.skin_presets import PRESETS, Preset
from scripts.preset_art import sprite as preset_sprite


ROOT = PROJECT / "assets" / "skins"
POSES = {
    "idle": ("#7964bd", ("空间观测员报到。今天从哪里开始？", "需要找大文件吗？我可以帮忙。"), (659, 784)),
    "scanning": ("#497cce", ("正在逐层翻找，稍等一下。", "遇到受保护的目录，我会绕过去。"), ()),
    "surprised": ("#d88565", ("发现了体积很大的缓存，来看看清单吧！", "这次的扫描结果很值得仔细看看。"), ()),
    "happy": ("#378d78", ("清理战报出炉！谢谢你陪我一起整理。", "整理完成，记得查收我们的战报。"), (659, 784, 988)),
    "warning": ("#b55477", ("等一下，先确认这个操作的影响。", "让我先核对清理范围和保护规则。"), (494, 370)),
}
LOOKS = {
    "idle": '<ellipse cx="145" cy="150" rx="7" ry="12"/><ellipse cx="205" cy="150" rx="7" ry="12"/>',
    "blink": '<path d="M138 150q7 8 14 0m46 0q7 8 14 0" fill="none" stroke="currentColor" stroke-width="4"/>',
    "scanning": '<path d="M132 147q11-9 20 0m46 0q9-9 20 0" fill="none" stroke="currentColor" stroke-width="4"/>',
    "surprised": '<circle cx="145" cy="150" r="9"/><circle cx="205" cy="150" r="9"/>',
    "happy": '<path d="M134 153q11-14 22 0m38 0q11-14 22 0" fill="none" stroke="currentColor" stroke-width="5"/>',
    "warning": '<path d="M135 137l19 7m42 0l19-7" fill="none" stroke="currentColor" stroke-width="4"/><circle cx="145" cy="153" r="6"/><circle cx="205" cy="153" r="6"/>',
}


def sprite(pose: str, accent: str) -> bytes:
    mouth = {
        "surprised": '<ellipse cx="175" cy="178" rx="7" ry="8" fill="#b95b76"/>',
        "warning": '<path d="M169 181q6-6 12 0" fill="none" stroke="#a45975" stroke-width="3"/>',
        "happy": '<path d="M165 173h20q-10 22-20 0" fill="#b95b76"/>',
    }.get(pose, '<path d="M167 175q8 10 16 0" fill="none" stroke="#a45975" stroke-width="3"/>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 350 336" width="350" height="336">
  <ellipse cx="175" cy="302" rx="110" ry="13" fill="#302451" opacity=".12"/>
  <path d="M74 199q-9-130 70-151h62q79 21 70 151l24 60q-58 43-125 25-67 18-125-25z" fill="#49366f"/>
  <path d="M117 91 96 32q-3-11 8-5l54 31zm116 0 21-59q3-11-8-5l-54 31z" fill="#49366f"/>
  <path d="m112 63-8-24 36 24zm126 0 8-24-36 24z" fill="#ed9db9"/>
  <path d="M107 290q9-67 68-69 59 2 68 69-68 29-136 0" fill="{accent}"/>
  <path d="m138 236 37 16 37-16-12 46h-50z" fill="#fff3ff"/>
  <path d="m161 253 14 5 14-5-3 18-11-5-11 5z" fill="#eb8da9"/>
  <rect x="160" y="202" width="30" height="32" rx="13" fill="#f2adac"/>
  <ellipse cx="175" cy="147" rx="79" ry="73" fill="#ffe0d9"/>
  <path d="M96 141q-10-60 34-78 56-32 103 1 30 21 22 84-20-42-48-62-23 36-73 45l19-27q-28 30-57 37" fill="#6d55a1"/>
  <path d="M113 99q8-20 32-26m56-6q22 6 34 26" fill="none" stroke="#9c82cf" stroke-width="7" stroke-linecap="round"/>
  <path d="m227 105 18 6m-20 1 17 6" stroke="#fff0a5" stroke-width="4" stroke-linecap="round"/>
  <g color="#403154" fill="#403154" stroke-linecap="round">{LOOKS[pose]}</g>
  <ellipse cx="127" cy="170" rx="12" ry="6" fill="#f7aabc"/>
  <ellipse cx="223" cy="170" rx="12" ry="6" fill="#f7aabc"/>
  {mouth}
  <path d="M60 114l4 12 12 4-12 4-4 12-4-12-12-4 12-4zm233 43 4 10 10 4-10 4-4 10-4-10-10-4 10-4z" fill="{accent}" opacity=".65"/>
</svg>
""".encode("utf-8")


def chime(notes: tuple[int, ...]) -> bytes:
    result = io.BytesIO()
    rate = 22050
    with wave.open(result, "wb") as stream:
        stream.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        for pitch in notes:
            samples = []
            for index in range(rate // 7):
                time = index / rate
                envelope = min(1, time * 100) * max(0, 1 - time * 7)
                value = int(3600 * envelope * math.sin(2 * math.pi * pitch * time))
                samples.append(struct.pack("<h", value))
            stream.writeframes(b"".join(samples))
    return result.getvalue()


def original_skin() -> dict[str, bytes]:
    states = {}
    resources = {}
    for mood, (accent, lines, notes) in POSES.items():
        image = f"sprites/{mood}.svg"
        state = {"image": image, "lines": lines}
        resources[image] = sprite(mood, accent)
        if notes:
            voice = f"sounds/{mood}.wav"
            state["voice"] = voice
            resources[voice] = chime(notes)
        states[mood] = state
    blink = "sprites/blink.svg"
    resources[blink] = sprite("blink", POSES["idle"][0])
    states["idle"]["blink"] = blink
    manifest = {"name": "小栞", "author": "空间观测站", "accent": "#7964BD", "states": states}
    resources["skin.json"] = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    return resources


def preset_skin(preset: Preset) -> dict[str, bytes]:
    states = {}
    resources = {}
    for mood, lines in zip(Mood, preset.dialogue, strict=True):
        name = mood.value
        image = f"sprites/{name}.svg"
        state = {"image": image, "lines": lines}
        states[name] = state
        resources[image] = preset_sprite(preset, name)
    blink = "sprites/blink.svg"
    resources[blink] = preset_sprite(preset, "blink")
    states["idle"]["blink"] = blink
    for mood, notes in (
        ("idle", (preset.note, round(preset.note * 1.2))),
        ("happy", (preset.note, round(preset.note * 1.25), round(preset.note * 1.5))),
        ("warning", (preset.note, round(preset.note * .8))),
    ):
        voice = f"sounds/{mood}.wav"
        resources[voice] = chime(notes)
        states[mood]["voice"] = voice
    manifest = {"name": preset.name, "author": "空间观测站 · 原创风格预设",
                "accent": preset.accent, "states": states}
    resources["skin.json"] = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    return resources


def generate(root: Path = ROOT) -> None:
    skins = {preset.folder: preset_skin(preset) for preset in PRESETS}
    files = {root / folder / name: data for folder, resources in skins.items()
             for name, data in resources.items()}
    for path, data in files.items():
        if path.exists() and path.read_bytes() != data:
            raise FileExistsError(f"现有资源包含不同内容，请先确认：{path}")
    for path, data in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            with path.open("xb") as handle:
                handle.write(data)


if __name__ == "__main__":
    generate()
