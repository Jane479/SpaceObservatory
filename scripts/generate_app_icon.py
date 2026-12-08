"""Render the original observatory mark as a multi-size Windows icon."""

import struct
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer


def generate() -> None:
    assets = Path(__file__).resolve().parents[1] / "assets"
    renderer = QSvgRenderer(str(assets / "observatory.svg"))
    if not renderer.isValid():
        raise ValueError("Could not render assets/observatory.svg")

    sizes = (16, 24, 32, 48, 64, 128, 256)
    directory = bytearray(struct.pack("<3H", 0, 1, len(sizes)))
    offset = 6 + 16 * len(sizes)
    frames = []
    for size in sizes:
        image = QImage(size, size, QImage.Format.Format_ARGB32)
        image.fill(0)
        with QPainter(image) as painter:
            renderer.render(painter)
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        if not image.save(buffer, "PNG"):
            raise ValueError(f"Could not encode the {size}px icon")
        frame = bytes(buffer.data())
        directory.extend(struct.pack("<4B2H2I", size % 256, size % 256, 0, 0, 1, 32, len(frame), offset))
        offset += len(frame)
        frames.append(frame)

    (assets / "observatory.ico").write_bytes(directory + b"".join(frames))


if __name__ == "__main__":
    generate()
