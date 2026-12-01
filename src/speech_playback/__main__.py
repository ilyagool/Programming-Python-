import argparse
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Прослушивание речевых записей")
    parser.add_argument("recording", nargs="?", type=Path, help="Путь к WAV или MP3")
    args = parser.parse_args(argv)

    from PySide6.QtWidgets import QApplication

    from .ui import MainWindow

    app = QApplication(sys.argv[:1])
    window = MainWindow(args.recording)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
