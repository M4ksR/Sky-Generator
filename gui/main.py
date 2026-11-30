import flet as ft
import asyncio
import io

from pathlib import Path
from PIL import Image, UnidentifiedImageError

from services.build_pipeline import create_resourcepack, open_output_folder

ORANGE = "#F47B20"
ORANGE_LIGHT = "#FFF1E3"
BACKGROUND = "#F7F8FA"
BORDER = "#E5E7EB"
TEXT = "#242832"
SECONDARY = "#717987"

def get_image_preview(image_path):
    with Image.open(image_path) as image:
        if image.size != (4096, 2048):
            raise ValueError(f"Неверное разрешение: {image.width} × {image.height}. Требуется 4096 × 2048")

        image.thumbnail((900, 450))
        image = image.convert("RGB")
        preview = io.BytesIO()
        image.save(preview, format="JPEG", quality=88)
        return preview.getvalue()

def main(page: ft.Page):
    page.title = "Sky-Generator"
    page.window.width = 940
    page.window.height = 685
    page.window.maximizable = False
    page.window.resizable = False
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = BACKGROUND
    page.padding = 26
    page.spacing = 0

    selected_image_path = None

    status_text = ft.Text("Выберите изображение для генерации",
                          size=13,
                          color=SECONDARY)

    preview_box = ft.Container(
        width=380,
        height=250,
        bgcolor="#FFF5EC",
        border_radius=12,
        alignment=ft.Alignment.CENTER,
        content=ft.Column(
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=12,
            controls=[
                ft.Icon(ft.Icons.IMAGE_OUTLINED, size=48, color="#E5AD81"),
                ft.Text("Предпросмотр изображения", color="#B48E72", size=14)
            ]
        )
    )

    preview_name = ft.Text("Файл не выбран", size=14, color=TEXT,
                           weight=ft.FontWeight.W_500,
                           max_lines=1,
                           overflow=ft.TextOverflow.ELLIPSIS)

    preview_size = ft.Text("—", size=13, color=SECONDARY)
    preview_status = ft.Text("Ожидается изображение", size=13, color=SECONDARY)
    preview_icon = ft.Icon(ft.Icons.INFO_OUTLINE, size=17, color=SECONDARY)

    file_name = ft.Text("Файл не выбран", size=13, color=SECONDARY,
                        max_lines=1,
                        overflow=ft.TextOverflow.ELLIPSIS)

    create_button = ft.Button(
        content="Создать ресурспак",
        width=385,
        height=46,
        bgcolor=ORANGE,
        color="#FFFFFF",
        disabled=True,
        elevation=0
    )

    def set_status(message, color=SECONDARY):
        status_text.value = message
        status_text.color = color
        page.update()

    async def choose_image(e):
        nonlocal selected_image_path

        files = await file_picker.pick_files(
            allow_multiple=False,
            file_type=ft.FilePickerFileType.CUSTOM,
            allowed_extensions=["png", "jpg", "jpeg"]
        )

        if not files:
            return

        selected_image_path = None
        create_button.disabled = True
        file_name.value = files[0].name
        preview_name.value = files[0].name
        preview_size.value = "—"
        preview_status.value = "Проверяем изображение"
        preview_status.color = SECONDARY
        preview_icon.name = ft.Icons.INFO_OUTLINE
        preview_icon.color = SECONDARY
        preview_box.content = ft.Column(
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.CENTER,
            controls=[
                ft.Icon(ft.Icons.IMAGE_OUTLINED, size=48, color="#E5AD81"),
                ft.Text("Предпросмотр изображения", color="#B48E72")
            ]
        )
        page.update()

        try:
            image_path = files[0].path
            if image_path is None:
                raise ValueError("Не удалось получить путь к изображению")

            image_path = Path(image_path)
            if image_path.suffix.lower() not in (".png", ".jpg", ".jpeg"):
                raise ValueError("Поддерживаются только PNG и JPG")

            preview_bytes = await asyncio.to_thread(get_image_preview, image_path)
            selected_image_path = image_path
            preview_box.content = ft.Image(
                src=preview_bytes,
                width=380,
                height=250,
                fit=ft.BoxFit.CONTAIN
            )
            preview_size.value = "4096 × 2048"
            preview_status.value = "Изображение подходит"
            preview_status.color = "#38905F"
            preview_icon.name = ft.Icons.CHECK_CIRCLE_OUTLINE
            preview_icon.color = "#38905F"
            create_button.disabled = False
            set_status("Изображение выбрано. Можно создавать ресурспак", "#38905F")

        except (OSError, ValueError, UnidentifiedImageError) as error:
            preview_status.value = "Изображение не подходит"
            preview_status.color = "#D84B3C"
            preview_icon.name = ft.Icons.ERROR_OUTLINE
            preview_icon.color = "#D84B3C"
            set_status(str(error), "#D84B3C")

    file_picker = ft.FilePicker()

    select_button = ft.Button(
        content="Выбрать файл",
        width=385,
        height=43,
        bgcolor=ORANGE_LIGHT,
        color="#D96712",
        elevation=0,
        on_click=choose_image
    )

    async def on_build_click(e):
        if selected_image_path is None:
            return

        create_button.disabled = True
        select_button.disabled = True
        create_button.content = "Генерация..."
        set_status("Создаём ресурспак. Это может занять некоторое время", ORANGE)

        try:
            await asyncio.to_thread(create_resourcepack, selected_image_path)
            set_status("Ресурспак успешно создан в output/Custom-Sky", "#38905F")
        except (OSError, RuntimeError) as error:
            set_status(str(error), "#D84B3C")
        finally:
            create_button.disabled = False
            select_button.disabled = False
            create_button.content = "Создать ресурспак"
            page.update()

    create_button.on_click = on_build_click

    def on_path_click(e):
        try:
            open_output_folder()
        except OSError as error:
            set_status(str(error), "#D84B3C")

    preview = ft.Container(
        width=423,
        height=430,
        padding=20,
        bgcolor="#FFFFFF",
        border=ft.Border.all(1, BORDER),
        border_radius=16,
        content=ft.Column(
            spacing=14,
            controls=[
                ft.Text("Предпросмотр", size=18, weight=ft.FontWeight.W_600, color=TEXT),
                preview_box,
                preview_name,
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text("Разрешение", color=SECONDARY, size=13),
                        preview_size
                    ]
                ),
                ft.Row(spacing=7, controls=[
                    preview_icon,
                    preview_status
                ])
            ]
        )
    )

    settings = ft.Container(
        width=423,
        height=430,
        padding=20,
        bgcolor="#FFFFFF",
        border=ft.Border.all(1, BORDER),
        border_radius=16,
        content=ft.Column(
            spacing=15,
            controls=[
                ft.Text("Настройки", size=18, weight=ft.FontWeight.W_600, color=TEXT),
                ft.Text("Панорамное изображение", color=SECONDARY, size=13),
                ft.Container(
                    width=385,
                    height=46,
                    padding=12,
                    border=ft.Border.all(1, BORDER),
                    border_radius=9,
                    content=ft.Row(spacing=10, controls=[
                        ft.Icon(ft.Icons.IMAGE_OUTLINED, size=20, color="#A1A7B0"),
                        ft.Container(content=file_name, expand=True)
                    ])
                ),
                select_button,
                ft.Divider(height=16, color=BORDER),
                ft.Text("Название ресурспака", color=SECONDARY, size=13),
                ft.Container(
                    width=385,
                    height=43,
                    bgcolor=BACKGROUND,
                    padding=12,
                    border_radius=9,
                    content=ft.Text("Custom-Sky", size=14, color=TEXT)
                ),
                ft.Container(expand=True),
                create_button
            ]
        )
    )

    github_link = ft.TextButton(
        content="Developed by M4ksR",
        url="https://github.com/M4ksR",
        style=ft.ButtonStyle(color=SECONDARY)
    )

    page.add(
        ft.Column(
            spacing=17,
            controls=[
                ft.Text("Sky-Generator", size=28,
                        weight=ft.FontWeight.BOLD, color=TEXT),
                ft.Row(
                    spacing=16,
                    controls=[preview, settings],
                    vertical_alignment=ft.CrossAxisAlignment.START
                ),
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Row(spacing=8, controls=[
                            ft.Icon(ft.Icons.INFO_OUTLINE, size=18, color=ORANGE),
                            ft.Container(content=status_text, width=580)
                        ]),
                        ft.TextButton(
                            content="Открыть папку",
                            icon=ft.Icons.FOLDER_OPEN,
                            style=ft.ButtonStyle(color="#D96712"),
                            on_click=on_path_click
                        )
                    ]
                ),
                ft.Divider(height=1, color=BORDER),
                ft.Row(
                    alignment=ft.MainAxisAlignment.CENTER,
                    controls=[github_link]
                )
            ]
        )
    )

if __name__ == "__main__":
    ft.run(main)
