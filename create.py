"""Выложить картинку."""
import os

from kivy.metrics import dp
from kivy.uix.screenmanager import Screen

import files
from ui import ERROR, SURFACE, Field, Picture, PillButton, Scroll, Text


class CreateScreen(Screen):
    def __init__(self, db, on_published, **kw):
        super().__init__(**kw)
        self.db = db
        self.on_published = on_published
        self.folder = os.path.join(db.data_dir, "posts")
        self.source = None
        self.preview = None

        scroll = Scroll(padding=(24, 24))
        self.box = scroll.box
        self.box.add_widget(Text("Новая картинка", 24, bold=True, halign="left"))
        self.choose = PillButton("Выбрать картинку", fill=SURFACE, height=dp(140))
        self.choose.bind(on_release=lambda *_: files.pick_image(self.set_source))
        self.box.add_widget(self.choose)
        self.title = Field("Введите название...")
        self.box.add_widget(self.title)
        self.message = Text("", 13, ERROR)
        self.box.add_widget(self.message)
        publish = PillButton("Опубликовать")
        publish.bind(on_release=lambda *_: self.publish())
        self.box.add_widget(publish)
        self.add_widget(scroll)

    def set_source(self, path):
        picture = Picture(path, radius=24)
        if picture.rect.texture is None:
            self.message.text = "Не получилось открыть эту картинку"
            return
        self.clear_preview()
        self.source = path
        self.preview = picture
        picture.size_hint_x = 0.7
        picture.pos_hint = {"center_x": 0.5}
        # ставим превью под заголовком
        self.box.add_widget(picture, index=len(self.box.children) - 1)
        self.choose.height = dp(52)
        self.choose.text = "Выбрать другую"
        self.message.text = ""

    def clear_preview(self):
        if self.preview:
            self.box.remove_widget(self.preview)
            self.preview = None

    def publish(self):
        user = self.db.current_user()
        if not self.source:
            self.message.text = "Сначала выберите картинку"
            return
        try:
            name = files.save_post(self.source, self.folder)
        except files.IMAGE_ERRORS:
            self.message.text = "Не получилось открыть эту картинку"
            return
        self.db.add_post(user["id"], name, self.title.text.strip()[:80])
        self.source = None
        self.clear_preview()
        self.title.text = ""
        self.message.text = ""
        self.choose.height = dp(140)
        self.choose.text = "Выбрать картинку"
        self.on_published()
