"""Профиль: аватарка, ник, свои картинки, выход."""
import os

from kivy.metrics import dp
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.screenmanager import Screen

import files
from ui import ERROR, MUTED, SURFACE, Avatar, Gap, Link, Masonry, PillButton, Scroll, Text


class ProfileScreen(Screen):
    def __init__(self, db, on_open, on_logout, **kw):
        super().__init__(**kw)
        self.db = db
        self.on_open = on_open
        self.user = None
        self.avatar_dir = os.path.join(db.data_dir, "avatars")

        scroll = Scroll(padding=(14, 28))
        box = scroll.box
        holder = AnchorLayout(size_hint_y=None, height=dp(120))
        self.avatar = Avatar(112)
        self.avatar.bind(on_release=lambda *_: self.pick_avatar())
        holder.add_widget(self.avatar)
        box.add_widget(holder)
        self.nick = Text("", 24, bold=True)
        self.email = Text("", 14, MUTED)
        self.message = Text("", 13, ERROR)
        change = PillButton("Поставить аватарку", fill=SURFACE, height=dp(46))
        change.bind(on_release=lambda *_: self.pick_avatar())
        logout = Link("Выйти из аккаунта", 14, MUTED)
        logout.bind(on_release=lambda *_: on_logout())
        self.section = Text("", 17, bold=True, halign="left")
        self.grid = Masonry()
        for widget in (self.nick, self.email, Gap(4), change, logout, self.message,
                       self.section, self.grid):
            box.add_widget(widget)
        self.add_widget(scroll)

    def refresh(self):
        self.user = self.db.current_user()
        if not self.user:
            return
        self.nick.text = "@" + self.user["nick"]
        self.email.text = self.user["email"]
        self.message.text = ""
        name = self.user["avatar"]
        self.avatar.show(os.path.join(self.avatar_dir, name) if name else None, self.user["nick"])
        posts = self.db.posts(self.user["id"])
        self.section.text = "Мои картинки" if posts else "У вас пока нет картинок"
        self.grid.fill(posts, os.path.join(self.db.data_dir, "posts"), self.on_open)

    def pick_avatar(self):
        if self.user:
            user_id = self.user["id"]
            files.pick_image(lambda path: self.save_avatar(user_id, path))

    def save_avatar(self, user_id, source):
        try:
            name = files.save_avatar(source, self.avatar_dir, user_id)
        except files.IMAGE_ERRORS:
            self.message.text = "Не получилось открыть эту картинку"
            return
        old = self.db.current_user()["avatar"]
        self.db.set_avatar(user_id, name)
        if old and os.path.exists(os.path.join(self.avatar_dir, old)):
            os.remove(os.path.join(self.avatar_dir, old))
        self.refresh()
