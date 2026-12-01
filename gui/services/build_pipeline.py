
import os
import shutil
import subprocess
import sys
import tempfile

from pathlib import Path


FROZEN = getattr(sys, "frozen", False)

if FROZEN:
    PROJECT_ROOT = Path(sys._MEIPASS)
    APP_ROOT = Path(sys.executable).resolve().parent
else:
    PROJECT_ROOT = Path(__file__).resolve().parents[2]
    APP_ROOT = PROJECT_ROOT

OUTPUT_FOLDER = APP_ROOT / "output"


def find_executable():
    if FROZEN:
        paths = [
            PROJECT_ROOT / "core" / "Sky-Generator.exe"
        ]
    else:
        paths = [
            PROJECT_ROOT / "cmake-build-release" / "Release" / "Sky-Generator.exe",
            PROJECT_ROOT / "build" / "Release" / "Sky-Generator.exe",
            PROJECT_ROOT / "build" / "Debug" / "Sky-Generator.exe",
            PROJECT_ROOT / "build" / "Sky-Generator.exe",
            PROJECT_ROOT / "build" / "Sky-Generator",
            PROJECT_ROOT / "build" / "Release" / "Sky-Generator",
            PROJECT_ROOT / "build" / "Debug" / "Sky-Generator",
            PROJECT_ROOT / "cmake-build-debug" / "Sky-Generator.exe"
        ]

    for path in paths:
        if path.is_file():
            return path

    raise FileNotFoundError("Не найден Sky-Generator.exe")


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
        raise FileNotFoundError(
            "Выбранное изображение больше не существует"
        )

    final_path = OUTPUT_FOLDER / "Custom-Sky"

    if final_path.exists():
        raise RuntimeError(
            "Ресурспак с таким именем уже создан"
        )

    OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(
        prefix="sky_input_",
        dir=APP_ROOT
    ) as temp_dir:

        work_dir = Path(temp_dir)

        shutil.copytree(
            PROJECT_ROOT / "templates",
            work_dir / "templates"
        )

        temp_path = work_dir / (
            "panorama" + image_path.suffix.lower()
        )

        shutil.copyfile(image_path, temp_path)

        result = subprocess.run(
            [str(exe_path), temp_path.name],
            cwd=work_dir,
            capture_output=True,
            creationflags=(
                subprocess.CREATE_NO_WINDOW
                if sys.platform == "win32"
                else 0
            )
        )

        if result.returncode != 0:
            message = (
                decode_output(result.stderr)
                or decode_output(result.stdout)
            )

            raise RuntimeError(
                message or
                f"Генератор завершился с кодом {result.returncode}"
            )

        generated_pack = work_dir / "output" / "Custom-Sky"

        if not (generated_pack / "pack.mcmeta").is_file():
            raise RuntimeError("Готовый ресурспак не найден")

        generated_pack.rename(final_path)

    return final_path


def open_output_folder():
    if not OUTPUT_FOLDER.is_dir():
        raise FileNotFoundError("Папка output ещё не создана")

    if sys.platform == "win32":
        os.startfile(str(OUTPUT_FOLDER))
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(OUTPUT_FOLDER)])
    else:
        subprocess.Popen(["xdg-open", str(OUTPUT_FOLDER)])
