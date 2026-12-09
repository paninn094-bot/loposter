"""Главная лента и просмотр одной картинки."""
import os

from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.screenmanager import Screen

import files
from ui import (ACCENT, MUTED, SURFACE, Avatar, Gap, Link, Masonry, Picture, PillButton,
                Scroll, Text)


class HomeScreen(Screen):
    def __init__(self, db, on_open, **kw):
        super().__init__(**kw)
        self.db = db
        self.on_open = on_open
        self.folder = os.path.join(db.data_dir, "posts")
        self.scroll = Scroll()
        self.scroll.box.add_widget(Text("loposter", 26, ACCENT, bold=True, halign="left"))
        self.empty = Text("", 15, MUTED)
        self.scroll.box.add_widget(self.empty)
        self.grid = Masonry()
        self.scroll.box.add_widget(self.grid)
        self.add_widget(self.scroll)

    def refresh(self):
        posts = self.db.posts()
        self.empty.text = "" if posts else "\n\n\n\nПока пусто.\nНажмите «Создать» и выложите первую картинку"
        self.grid.fill(posts, self.folder, self.on_open)


class ViewScreen(Screen):
    """Картинка крупно: автор, скачать, удалить свою."""

    def __init__(self, db, on_back, **kw):
        super().__init__(**kw)
        self.db = db
        self.on_back = on_back
        self.folder = os.path.join(db.data_dir, "posts")
        self.scroll = Scroll()
        self.add_widget(self.scroll)

    def show(self, post):
        self.post = post
        self.confirm = False
        box = self.scroll.box
        box.clear_widgets()
        back = Link("‹  Назад", 16, halign="left")
        back.bind(on_release=lambda *_: self.on_back())
        box.add_widget(back)
        box.add_widget(Picture(os.path.join(self.folder, post["filename"]), radius=24, crop=False))
        if post["title"]:
            box.add_widget(Text(post["title"], 21, bold=True, halign="left"))

        author = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(10))
        avatar = Avatar(40)
        path = os.path.join(self.db.data_dir, "avatars", post["avatar"]) if post["avatar"] else None
        avatar.show(path, post["nick"])
        author.add_widget(avatar)
        name = Text("@" + post["nick"], 15, bold=True, halign="left")
        name.pos_hint = {"center_y": 0.5}
        author.add_widget(name)
        box.add_widget(author)

        button = PillButton("Скачать")
        button.bind(on_release=lambda *_: self.download())
        box.add_widget(button)
        self.message = Text("", 13, MUTED)
        box.add_widget(self.message)
        user = self.db.current_user()
        if user and user["id"] == post["user_id"]:
            self.delete_button = PillButton("Удалить", fill=SURFACE)
            self.delete_button.bind(on_release=lambda *_: self.delete(user["id"]))
            box.add_widget(self.delete_button)
        box.add_widget(Gap(10))
        self.scroll.scroll_y = 1

    def download(self):
        try:
            path = files.download(self.folder, self.post["filename"], self.post["title"])
        except OSError:
            self.message.text = "Не получилось сохранить картинку"
        else:
            self.message.text = f"Сохранено: {path}"

    def delete(self, user_id):
        if not self.confirm:  # удаляем только со второго нажатия
            self.confirm = True
            self.delete_button.text = "Точно удалить? Нажмите ещё раз"
            return
        if self.db.delete_post(self.post["id"], user_id):
            files.delete_post_files(self.folder, self.post["filename"])
        self.on_back()
