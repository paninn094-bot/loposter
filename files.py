"""Работа с картинками: выбор файла, сохранение, скачивание."""
import os
import re
import shutil
import subprocess
import sys
import threading
import uuid

from PIL import Image as PILImage, ImageOps
from kivy.clock import Clock
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.popup import Popup
from kivy.utils import platform

# Системное окно выбора файла запускается отдельным процессом,
# чтобы tkinter не конфликтовал с окном приложения
PICKER = """
import sys, tkinter
from tkinter import filedialog
root = tkinter.Tk(); root.withdraw(); root.attributes('-topmost', True)
path = filedialog.askopenfilename(title='Выберите картинку',
    filetypes=[('Картинки', '*.png *.jpg *.jpeg *.webp *.bmp')])
sys.stdout.buffer.write((path or '').encode('utf-8'))
"""
IMAGE_ERRORS = (OSError, ValueError, SyntaxError, PILImage.DecompressionBombError)
_busy = False


def pick_image(on_chosen):
    """Открывает выбор картинки и вызывает on_chosen(путь)."""
    global _busy
    if platform == "android":
        return _android_picker(on_chosen)
    if platform not in ("win", "linux", "macosx"):
        return _kivy_dialog(on_chosen)
    if _busy:
        return
    _busy = True

    def work():
        try:
            result = subprocess.run([sys.executable, "-c", PICKER], capture_output=True)
            ok = result.returncode == 0
            path = result.stdout.decode("utf-8").strip() if ok else ""
        except OSError:
            ok, path = False, ""

        def done(*_):
            global _busy
            _busy = False
            if not ok:
                _kivy_dialog(on_chosen)
            elif path:
                on_chosen(path)

        Clock.schedule_once(done)

    threading.Thread(target=work, daemon=True).start()


def _kivy_dialog(on_chosen):
    """Запасной выбор файла (ПК без tkinter)."""
    start = os.path.expanduser("~")
    chooser = FileChooserListView(path=start, filters=["*.png", "*.jpg", "*.jpeg", "*.webp"])
    popup = Popup(title="Выберите картинку", content=chooser, size_hint=(0.95, 0.85))

    def chosen(_, selection, *__):
        if selection:
            popup.dismiss()
            on_chosen(selection[0])

    chooser.bind(on_submit=chosen)
    popup.open()


PICK_CODE = 4711


def _android_picker(on_chosen):
    """Системный выбор фото на Android (разрешения не нужны)."""
    from android import activity
    from jnius import autoclass

    Intent = autoclass("android.content.Intent")
    current = autoclass("org.kivy.android.PythonActivity").mActivity

    def on_result(request, result, intent):
        if request != PICK_CODE:
            return
        activity.unbind(on_activity_result=on_result)
        if result != -1 or intent is None:  # -1 = RESULT_OK
            return
        path = os.path.join(current.getCacheDir().getAbsolutePath(), "picked_image")
        try:
            descriptor = current.getContentResolver().openFileDescriptor(intent.getData(), "r")
            with os.fdopen(descriptor.detachFd(), "rb") as src, open(path, "wb") as dst:
                shutil.copyfileobj(src, dst)
        except Exception as error:  # ошибки Java не должны закрывать приложение
            print("Не удалось прочитать картинку:", error)
            return
        Clock.schedule_once(lambda *_: on_chosen(path))

    activity.unbind(on_activity_result=on_result)
    activity.bind(on_activity_result=on_result)
    intent = Intent(Intent.ACTION_GET_CONTENT)
    intent.setType("image/*")
    intent.addCategory(Intent.CATEGORY_OPENABLE)
    current.startActivityForResult(intent, PICK_CODE)


def _android_download(source, filename):
    """Сохраняет картинку в галерею: Pictures/loposter."""
    from jnius import autoclass

    ContentValues = autoclass("android.content.ContentValues")
    Media = autoclass("android.provider.MediaStore$Images$Media")
    current = autoclass("org.kivy.android.PythonActivity").mActivity
    resolver = current.getContentResolver()

    values = ContentValues()
    values.put("_display_name", filename)
    values.put("mime_type", "image/png" if filename.endswith(".png") else "image/jpeg")
    values.put("relative_path", "Pictures/loposter")
    try:
        uri = resolver.insert(Media.EXTERNAL_CONTENT_URI, values)
        descriptor = resolver.openFileDescriptor(uri, "w")
        with open(source, "rb") as src, os.fdopen(descriptor.detachFd(), "wb") as dst:
            shutil.copyfileobj(src, dst)
    except Exception as error:
        raise OSError(str(error))
    return "Галерея, альбом loposter"


def _open(source):
    with PILImage.open(source) as img:
        img = ImageOps.exif_transpose(img)
        alpha = img.mode in ("RGBA", "LA", "PA") or "transparency" in img.info
        return img.convert("RGBA" if alpha else "RGB")


def save_avatar(source, folder, user_id):
    """Квадрат 512x512. Возвращает имя файла."""
    os.makedirs(folder, exist_ok=True)
    name = f"{user_id}_{uuid.uuid4().hex[:8]}.png"
    ImageOps.fit(_open(source), (512, 512)).save(os.path.join(folder, name))
    return name


def save_post(source, folder):
    """Сохраняет картинку и маленькую копию для ленты. Возвращает имя файла."""
    os.makedirs(folder, exist_ok=True)
    img = _open(source)
    img.thumbnail((2048, 2048))
    name = uuid.uuid4().hex + (".png" if img.mode == "RGBA" else ".jpg")
    img.save(os.path.join(folder, name), quality=92)
    img.thumbnail((500, 1000))
    img.save(os.path.join(folder, "thumb_" + name), quality=88)
    return name


def delete_post_files(folder, name):
    for file in (name, "thumb_" + name):
        path = os.path.join(folder, file)
        if os.path.exists(path):
            os.remove(path)


def download(folder, name, title):
    """Скачивает картинку (ПК: Загрузки/loposter, Android: галерея). Возвращает, куда."""
    stem = re.sub(r"[^\w\- ]", "", title).strip()[:40] or "loposter"
    ext = os.path.splitext(name)[1]
    if platform == "android":
        return _android_download(os.path.join(folder, name), stem + ext)
    target_dir = os.path.join(os.path.expanduser("~"), "Downloads", "loposter")
    os.makedirs(target_dir, exist_ok=True)
    target = os.path.join(target_dir, stem + ext)
    number = 2
    while os.path.exists(target):
        target = os.path.join(target_dir, f"{stem} {number}{ext}")
        number += 1
    shutil.copyfile(os.path.join(folder, name), target)
    return target
