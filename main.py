"""loposter. Запуск:  python main.py"""
import os

from kivy.config import Config
from kivy.utils import platform

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MOBILE = platform in ("android", "ios")

if not MOBILE:  # на ПК открываем окно в форме телефона
    Config.set("graphics", "width", "400")
    Config.set("graphics", "height", "760")
    Config.set("input", "mouse", "mouse,disable_multitouch")
Config.set("kivy", "exit_on_escape", "0")

from kivy.animation import Animation
from kivy.app import App
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import FadeTransition, Screen, ScreenManager

from auth import AuthScreen
from create import CreateScreen
from database import Database
from home import HomeScreen, ViewScreen
from profile_page import ProfileScreen
from ui import ACCENT, BG, MUTED, SURFACE, WHITE, Icon


class NavButton(ButtonBehavior, FloatLayout):
    def __init__(self, kind, title, **kw):
        super().__init__(**kw)
        with self.canvas.before:
            self.pill_color = Color(*ACCENT[:3], 0)
            self.pill = RoundedRectangle(radius=[dp(16)])
        self.icon = Icon(kind, pos_hint={"center_x": 0.5, "center_y": 0.64})
        self.label = Label(text=title, font_size=sp(11), size_hint=(1, None), height=dp(16),
                           pos_hint={"center_x": 0.5, "center_y": 0.24})
        self.add_widget(self.icon)
        self.add_widget(self.label)
        self.bind(pos=self._place, size=self._place)

    def _place(self, *_):
        self.pill.size = (dp(58), dp(34))
        self.pill.pos = (self.center_x - dp(29), self.y + self.height * 0.64 - dp(17))

    def set_active(self, active):
        self.icon.color = WHITE if active else MUTED
        self.label.color = WHITE if active else MUTED
        self.label.bold = active
        Animation.cancel_all(self.pill_color)
        Animation(a=1 if active else 0, d=0.25).start(self.pill_color)


class MainScreen(Screen):
    """Страницы приложения и нижнее меню."""

    def __init__(self, db, on_logout, **kw):
        super().__init__(**kw)
        root = BoxLayout(orientation="vertical")
        self.pages = ScreenManager(transition=FadeTransition(duration=0.18, clearcolor=BG))
        self.home = HomeScreen(db, self.open_post, name="home")
        self.create = CreateScreen(db, lambda: self.show("home"), name="create")
        self.profile = ProfileScreen(db, self.open_post, on_logout, name="profile")
        self.view = ViewScreen(db, self.close_post, name="view")
        for page in (self.home, self.create, self.profile, self.view):
            self.pages.add_widget(page)
        root.add_widget(self.pages)

        bar = BoxLayout(size_hint_y=None, height=dp(74), padding=[dp(10), dp(4)])
        with bar.canvas.before:
            Color(*SURFACE)
            rect = RoundedRectangle(radius=[dp(26), dp(26), 0, 0])
        bar.bind(pos=lambda w, v: setattr(rect, "pos", v), size=lambda w, v: setattr(rect, "size", v))
        self.buttons = {
            "home": NavButton("home", "Главная"),
            "create": NavButton("add", "Создать"),
            "profile": NavButton("profile", "Профиль"),
        }
        for name, button in self.buttons.items():
            button.bind(on_release=lambda _, n=name: self.show(n))
            bar.add_widget(button)
        root.add_widget(bar)
        self.add_widget(root)
        self.last = "home"
        self.show("home")

    def show(self, name):
        if name in ("home", "profile"):
            getattr(self, name).refresh()
        self.pages.current = name
        for key, button in self.buttons.items():
            button.set_active(key == name)

    def open_post(self, post):
        self.last = self.pages.current
        self.view.show(post)
        self.pages.current = "view"

    def close_post(self):
        self.show(self.last)


class LoposterApp(App):
    title = "loposter"
    icon = os.path.join(BASE_DIR, "icon.png")

    def build(self):
        Window.clearcolor = BG
        Window.softinput_mode = "below_target"  # клавиатура не закрывает поле
        Window.bind(on_keyboard=self.on_key)
        self.db = Database(self.user_data_dir if MOBILE else os.path.join(BASE_DIR, "data"))

        self.root_sm = ScreenManager(transition=FadeTransition(duration=0.25, clearcolor=BG))
        self.auth = AuthScreen(self.db, self.open_main, name="auth")
        self.root_sm.add_widget(self.auth)
        if self.db.current_user():  # устройство уже авторизовано
            self.open_main()
        return self.root_sm

    def on_start(self):
        Window.raise_window()
        if self.root_sm.current == "auth":
            self.auth.steps["email"].on_enter()

    def open_main(self):
        if self.root_sm.has_screen("main"):
            self.root_sm.remove_widget(self.root_sm.get_screen("main"))
        self.root_sm.add_widget(MainScreen(self.db, self.logout, name="main"))
        self.root_sm.current = "main"

    def logout(self):
        self.db.end_session()
        self.auth.reset()
        self.root_sm.current = "auth"

    def on_key(self, window, key, *args):
        if key != 27:  # Esc на ПК и кнопка «Назад» на Android
            return False
        if self.root_sm.current == "auth":
            return self.auth.go_back()
        main = self.root_sm.get_screen("main")
        if main.pages.current == "view":
            main.close_post()
            return True
        if main.pages.current != "home":
            main.show("home")
            return True
        return False


if __name__ == "__main__":
    LoposterApp().run()
