import os
import shutil
import subprocess
import sys
import tempfile

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_FOLDER = PROJECT_ROOT / "output"

def find_executable():
    paths = [
        PROJECT_ROOT / "build" / "Debug" / "Sky-Generator.exe",
        PROJECT_ROOT / "build" / "Release" / "Sky-Generator.exe",
        PROJECT_ROOT / "build" / "Sky-Generator.exe",
        PROJECT_ROOT / "build" / "Debug" / "Sky-Generator",
        PROJECT_ROOT / "build" / "Release" / "Sky-Generator",
        PROJECT_ROOT / "build" / "Sky-Generator",
        PROJECT_ROOT / "cmake-build-debug" / "Sky-Generator.exe"
    ]

    for path in paths:
        if path.is_file():
            return path

    raise FileNotFoundError("Не найден Sky-Generator.exe. Сначала соберите C++ проект через CMake")

def decode_output(data):
    if not data:
        return ""

    try:
        return data.decode("utf-8").strip()
    except UnicodeDecodeError:
        encoding = "mbcs" if sys.platform == "win32" else "utf-8"
        return data.decode(encoding, errors="replace").strip()

def create_resourcepack(image_path):
    exe_path = find_executable()
    image_path = Path(image_path)

    if not image_path.is_file():
        raise FileNotFoundError("Выбранное изображение больше не существует")

    with tempfile.TemporaryDirectory(prefix="sky_input_", dir=PROJECT_ROOT) as temp_dir:
        temp_path = Path(temp_dir) / ("panorama" + image_path.suffix.lower())
        shutil.copyfile(image_path, temp_path)

        relative_path = temp_path.relative_to(PROJECT_ROOT)
        result = subprocess.run(
            [str(exe_path), str(relative_path)],
            cwd=PROJECT_ROOT,
            capture_output=True
        )

    if result.returncode != 0:
        message = decode_output(result.stderr) or decode_output(result.stdout)
        raise RuntimeError(message or f"Генератор завершился с кодом {result.returncode}")

    if not (OUTPUT_FOLDER / "Custom-Sky" / "pack.mcmeta").is_file():
        raise RuntimeError("Генератор завершился, но готовый ресурспак не найден")

    return OUTPUT_FOLDER / "Custom-Sky"

def open_output_folder():
    if not OUTPUT_FOLDER.is_dir():
        raise FileNotFoundError("Папка output ещё не создана")

    if sys.platform == "win32":
        os.startfile(str(OUTPUT_FOLDER))
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(OUTPUT_FOLDER)])
    else:
        subprocess.Popen(["xdg-open", str(OUTPUT_FOLDER)])
