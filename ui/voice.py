from PySide6.QtCore import QObject, QUrl

from core.mascot import Mood
from core.skins import Skin


class Voice(QObject):
    def __init__(self, enabled: bool, volume: int, parent=None):
        super().__init__(parent)
        self.enabled = enabled
        self.volume = volume
        self._sound = None
        self._audio = None

    def set_enabled(self, enabled: bool):
        self.enabled = enabled
        if not enabled:
            self.stop()

    def set_volume(self, volume: int):
        self.volume = volume
        output = self._audio if self._audio is not None else self._sound
        if output is not None:
            output.setVolume(volume / 100)

    def stop(self):
        sound, self._sound = self._sound, None
        audio, self._audio = self._audio, None
        if sound is not None:
            sound.stop()
            sound.setSource(QUrl())
            if audio is not None:
                sound.setAudioOutput(None)
                audio.deleteLater()
            sound.deleteLater()

    def play(self, skin: Skin, mood: Mood):
        if not self.enabled:
            return
        self.stop()
        voice = skin.states[mood].voice
        if not voice:
            return
        try:
            path = skin.asset(voice)
        except (OSError, ValueError):
            return
        url = QUrl.fromLocalFile(str(path))
        if path.suffix.casefold() == ".mp3":
            from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer

            self._audio = QAudioOutput(self)
            self._audio.setVolume(self.volume / 100)
            self._sound = QMediaPlayer(self)
            self._sound.setAudioOutput(self._audio)
            self._sound.setSource(url)
            self._sound.play()
            return
        from PySide6.QtMultimedia import QSoundEffect

        sound = QSoundEffect(self)
        self._sound = sound
        sound.setVolume(self.volume / 100)

        def start_when_ready():
            if self._sound is sound and self.enabled and sound.status() == QSoundEffect.Status.Ready:
                sound.play()

        sound.statusChanged.connect(start_when_ready)
        sound.setSource(url)
