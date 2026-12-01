from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFileDialog, QLabel, QPushButton, QVBoxLayout, QWidget


class MainWindow(QWidget):
    def __init__(self, recording: Path | None = None) -> None:
        super().__init__()
        self.setWindowTitle("Прослушивание речевых записей")
        self.setMinimumWidth(420)

        self.recording: Path | None = None
        self.status = QLabel("Выберите запись WAV или MP3.")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)

        open_button = QPushButton("Открыть файл…")
        open_button.clicked.connect(self.open_recording)
        layout = QVBoxLayout(self)
        layout.addWidget(open_button)
        layout.addWidget(self.status)
        if recording is not None:
            self.select_recording(recording)

    def open_recording(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(
            self, "Выберите запись", "", "Звуковые записи (*.wav *.mp3)"
        )
        if filename:
            self.select_recording(Path(filename))

    def select_recording(self, path: Path) -> None:
        if path.suffix.lower() not in {".wav", ".mp3"} or not path.is_file():
            self.status.setText("Укажите существующий файл WAV или MP3.")
            return
        self.recording = path
        self.status.setText(f"Выбран файл: {path.name}")
