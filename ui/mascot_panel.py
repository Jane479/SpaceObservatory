from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QByteArray, QRectF, QSignalBlocker, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QIcon, QImage, QImageReader, QMovie, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QComboBox, QLabel, QPushButton, QVBoxLayout, QWidget

from core.mascot import Mood
from core.skins import Skin
from utils.i18n import tr


PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
DISPLAY = QSize(248, 248)


@dataclass
class _PngFrame:
    properties: tuple[int, ...]
    compressed: list[bytes]


def _chunk(name: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))


def _apng(path: Path) -> tuple[list[tuple[QPixmap, int]], int]:
    data = path.read_bytes()
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError(tr("不是 PNG 文件。"))
    header = b""
    palette = []
    frames: list[_PngFrame] = []
    limit, plays = 0, 0
    offset = 8
    while offset + 12 <= len(data):
        size, name = struct.unpack_from(">I4s", data, offset)
        if size > len(data) - offset - 12:
            raise ValueError(tr("PNG 数据不完整。"))
        part = data[offset + 8:offset + 8 + size]
        offset += size + 12
        if name == b"IHDR" and size == 13:
            header = part
        elif name == b"acTL" and size == 8:
            limit, plays = struct.unpack(">II", part)
        elif name in {b"PLTE", b"tRNS", b"gAMA", b"sRGB", b"cHRM", b"sBIT"}:
            palette.append(_chunk(name, part))
        elif name == b"fcTL" and size == 26:
            frames.append(_PngFrame(struct.unpack(">IIIIIHHBB", part), []))
        elif name == b"fdAT" and size >= 4 and frames:
            frames[-1].compressed.append(part[4:])
        elif name == b"IDAT" and frames:
            frames[-1].compressed.append(part)
        elif name == b"IEND":
            break
    if not limit:
        return [], 0
    if not header or limit != len(frames) or limit > 240:
        raise ValueError(tr("APNG 帧数无效或超过上限。"))
    width, height = struct.unpack_from(">II", header)
    if not (0 < width <= 2048 and 0 < height <= 2048 and width * height * limit <= 40_000_000):
        raise ValueError(tr("APNG 画布或动画大小超过上限。"))
    canvas = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
    canvas.fill(Qt.GlobalColor.transparent)
    result = []
    for frame in frames:
        _, w, h, x, y, duration, divisor, dispose, blend = frame.properties
        if not (w and h and x + w <= width and y + h <= height and dispose <= 2 and blend <= 1):
            raise ValueError(tr("APNG 帧画布无效。"))
        frame_png = (PNG_SIGNATURE + _chunk(b"IHDR", struct.pack(">II", w, h) + header[8:])
                     + b"".join(palette) + b"".join(_chunk(b"IDAT", p) for p in frame.compressed)
                     + _chunk(b"IEND", b""))
        image = QImage.fromData(frame_png, b"PNG")
        if image.isNull():
            raise ValueError(tr("APNG 帧无法解码。"))
        previous = canvas.copy() if dispose == 2 else None
        painter = QPainter(canvas)
        if blend == 0:
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        painter.drawImage(x, y, image)
        painter.end()
        scaled = canvas.scaled(DISPLAY, Qt.AspectRatioMode.KeepAspectRatio,
                               Qt.TransformationMode.SmoothTransformation)
        result.append((QPixmap.fromImage(scaled), max(20, round(1000 * duration / (divisor or 100)))))
        if dispose == 1:
            painter = QPainter(canvas)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
            painter.fillRect(x, y, w, h, QColor(Qt.GlobalColor.transparent))
            painter.end()
        elif previous is not None:
            canvas = previous
    return result, plays


class MascotPanel(QWidget):
    clicked = Signal()
    skin_changed = Signal(str)

    def __init__(self, skin: Skin, parent=None):
        super().__init__(parent)
        self.setObjectName("portrait")
        self.skin = skin
        self.mood = Mood.IDLE
        self.line = ""
        self._movie = None
        self._frames = []
        self._index = self._cycle = self._plays = 0
        self._asset_timer = QTimer(self)
        self._asset_timer.setSingleShot(True)
        self._asset_timer.timeout.connect(self._next_frame)
        self._blink_timer = QTimer(self)
        self._blink_timer.setInterval(4400)
        self._blink_timer.timeout.connect(self._blink)

        self.chooser = QComboBox()
        self.chooser.setAccessibleName(tr("快捷切换角色"))
        self.chooser.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.chooser.setMinimumContentsLength(10)
        self.chooser.currentIndexChanged.connect(self._emit_selection)
        caption = QLabel(tr("快捷切换角色"))
        caption.setObjectName("subtitle")
        self.portrait = QPushButton()
        self.portrait.setObjectName("dialogue")
        self.portrait.setAccessibleName(tr("与看板娘互动"))
        self.portrait.setToolTip(tr("点击互动"))
        self.portrait.setIconSize(DISPLAY)
        self.portrait.setFixedSize(DISPLAY)
        self.portrait.clicked.connect(self.clicked)
        self.dialogue = QLabel()
        self.dialogue.setObjectName("mascotBubble")
        self.dialogue.setWordWrap(True)
        self.dialogue.setTextFormat(Qt.TextFormat.PlainText)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 17, 16, 18)
        layout.setSpacing(8)
        layout.addWidget(caption)
        layout.addWidget(self.chooser)
        layout.addStretch()
        layout.addWidget(self.portrait, alignment=Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self.dialogue)
        layout.addStretch()
        self.show_pose(Mood.IDLE)

    def _emit_selection(self):
        key = self.chooser.currentData()
        if key:
            self.skin_changed.emit(key)

    def sync_skins(self, skins: dict[str, Skin], active: str):
        with QSignalBlocker(self.chooser):
            self.chooser.clear()
            for key, skin in skins.items():
                self.chooser.addItem(skin.display_name, key)
            self.chooser.setCurrentIndex(self.chooser.findData(active))
        self.chooser.setToolTip(skins[active].display_name)

    def show_pose(self, mood: Mood) -> str:
        self.mood = mood
        self.line = self.skin.line_for(mood)
        self.dialogue.setText(self.line)
        self.stop_motion()
        pose = self.skin.states[mood]
        try:
            self._show_image(self.skin.asset(pose.image))
            if mood == Mood.IDLE and pose.blink:
                self._blink_timer.start()
        except (OSError, ValueError):
            self.portrait.setIcon(QIcon())
        return self.line

    def stop_motion(self):
        self._asset_timer.stop()
        self._blink_timer.stop()
        self._frames = []
        movie, self._movie = self._movie, None
        if movie is not None:
            movie.stop()
            movie.setFileName("")
            movie.deleteLater()

    def _show_image(self, path: Path):
        extension = path.suffix.casefold()
        if extension in {".png", ".apng"}:
            self._frames, self._plays = _apng(path)
            if self._frames:
                self._cycle = self._index = 0
                self._next_frame()
                return
        if extension in {".gif", ".webp"} and QImageReader(str(path)).supportsAnimation():
            movie = QMovie(str(path), QByteArray(), self)
            self._movie = movie
            movie.frameChanged.connect(lambda _: self._install_icon(movie.currentPixmap()))
            movie.start()
        else:
            self._install_icon(self._static(path))

    def _static(self, path: Path) -> QPixmap:
        if path.suffix.casefold() == ".svg":
            svg = QSvgRenderer(str(path))
            ratio = self.devicePixelRatioF()
            icon = QPixmap(DISPLAY * ratio)
            icon.setDevicePixelRatio(ratio)
            icon.fill(Qt.GlobalColor.transparent)
            painter = QPainter(icon)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            svg.render(painter, QRectF(0, 0, DISPLAY.width(), DISPLAY.height()))
            painter.end()
            return icon
        reader = QImageReader(str(path))
        if path.suffix.casefold() == ".apng":
            reader.setFormat(QByteArray(b"png"))
        native = reader.size()
        if native.width() > 0 and native.height() > 0:
            reader.setScaledSize(native.scaled(DISPLAY, Qt.AspectRatioMode.KeepAspectRatio))
        return QPixmap.fromImage(reader.read())

    def _install_icon(self, icon: QPixmap):
        if icon.deviceIndependentSize().width() > DISPLAY.width() or (
            icon.deviceIndependentSize().height() > DISPLAY.height()
        ):
            icon = icon.scaled(DISPLAY * icon.devicePixelRatio(), Qt.AspectRatioMode.KeepAspectRatio,
                               Qt.TransformationMode.SmoothTransformation)
        self.portrait.setIcon(QIcon(icon))

    def _next_frame(self):
        frame, duration = self._frames[self._index]
        self._install_icon(frame)
        self._index += 1
        if self._index >= len(self._frames):
            self._index = 0
            self._cycle += 1
        if not self._plays or self._cycle < self._plays:
            self._asset_timer.start(duration)

    def _blink(self):
        pose = self.skin.states[Mood.IDLE]
        try:
            self._install_icon(self._static(self.skin.asset(pose.blink)))
        except (OSError, ValueError):
            return

        def reopen():
            if self._blink_timer.isActive() and self.mood == Mood.IDLE and self.skin.states[Mood.IDLE] is pose:
                try:
                    self._install_icon(self._static(self.skin.asset(pose.image)))
                except (OSError, ValueError):
                    pass

        QTimer.singleShot(140, reopen)
