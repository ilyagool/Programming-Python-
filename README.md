# Раздельное прослушивание двух источников речи

Учебное настольное приложение для Windows. Первый этап включает выбор файла и отдельный модуль декодирования. Разделение речи и воспроизведение появятся на следующих этапах.

## Настройка

Установите Python 3.11 x64 и FFmpeg с FFprobe. Добавьте папку с исполняемыми файлами FFmpeg в PATH и проверьте команды в новом PowerShell.

```powershell
ffmpeg -version
ffprobe -version
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
.\.venv\Scripts\python.exe -m speech_playback
```

Исходные записи и расшифровки храните в local/. Веса в будущем этапе будут размещаться в models/weights/ по манифесту версий. Для первого этапа модели не нужны. В tests/fixtures/ добавляйте только разрешённые демонстрационные файлы.

## Проверка декодирования

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_audio.py
```

Интеграционные проверки требуют FFmpeg и FFprobe. Проверка лимита использует временную синтетическую запись. Подробности проектирования приведены в [плане](specs/001-speech-source-playback/plan.md).
