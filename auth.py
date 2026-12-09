"""Авторизация: почта -> (пароль для входа) или (новый пароль -> @ник)."""
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.screenmanager import Screen, ScreenManager, SlideTransition

from database import check_email, check_nick, check_password
from ui import ACCENT, ERROR, MUTED, Field, Gap, Link, Logo, PillButton, Text


class Step(Screen):
    """Один шаг авторизации: заголовок, поле, подсказка и кнопка."""

    def __init__(self, flow, name, title, subtitle, hint, button, on_submit,
                 password=False, back=None, **kw):
        super().__init__(name=name, **kw)
        self.on_submit = on_submit
        self.back = back
        root = FloatLayout()
        anchor = AnchorLayout(anchor_y="center", padding=[dp(28), 0], pos_hint={"x": 0, "y": 0})
        box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(12))
        box.bind(minimum_height=box.setter("height"))

        box.add_widget(Logo())
        box.add_widget(Text("loposter", 18, ACCENT, bold=True))
        box.add_widget(Gap(8))
        box.add_widget(Text(title, 26, bold=True))
        self.subtitle = Text(subtitle, 14, MUTED)
        box.add_widget(self.subtitle)
        box.add_widget(Gap(10))
        self.field = Field(hint, password=password)
        self.field.bind(on_text_validate=lambda *_: self.submit(),
                        text=lambda *_: self.show_error(""))
        box.add_widget(self.field)
        self.error = Text("", 13, ERROR)
        box.add_widget(self.error)
        btn = PillButton(button)
        btn.bind(on_release=lambda *_: self.submit())
        box.add_widget(btn)
        if password:
            toggle = Link("Показать пароль", 13, MUTED)
            toggle.bind(on_release=lambda w: self._toggle(w))
            box.add_widget(toggle)
        anchor.add_widget(box)
        root.add_widget(anchor)

        if back:
            link = Link("‹  Назад", 16, size_hint_x=None, width=dp(100),
                        pos_hint={"x": 0.02, "top": 0.97})
            link.bind(on_release=lambda *_: flow.go(back, forward=False))
            root.add_widget(link)
        self.add_widget(root)

    def _toggle(self, link):
        self.field.password = not self.field.password
        link.text = "Показать пароль" if self.field.password else "Скрыть пароль"

    def submit(self):
        error = self.on_submit(self.field.text)
        if error:
            self.show_error(error)

    def show_error(self, text):
        self.error.text = text

    def on_enter(self, *_):
        Clock.schedule_once(lambda *_: setattr(self.field, "focus", True), 0.05)

    def on_pre_leave(self, *_):
        self.field.focus = False


class AuthScreen(Screen):
    def __init__(self, db, on_login, **kw):
        super().__init__(**kw)
        self.db = db
        self.on_login = on_login
        self.reset()

    def reset(self):
        """Чистый вход: все поля пустые, начинаем с почты."""
        self.clear_widgets()
        self.email = ""
        self.password = ""
        self.sm = ScreenManager(transition=SlideTransition(duration=0.35))
        self.steps = {
            "email": Step(self, "email", "Добро пожаловать", "Войдите или создайте аккаунт",
                          "Введите почту...", "Продолжить", self.submit_email),
            "login": Step(self, "login", "С возвращением", "", "Введите пароль...", "Войти",
                          self.submit_login, password=True, back="email"),
            "password": Step(self, "password", "Придумайте пароль", "На латинице, минимум 6 символов",
                             "Введите новый пароль...", "Продолжить", self.submit_password,
                             password=True, back="email"),
            "nick": Step(self, "nick", "Придумайте ник", "По нему вас будут узнавать",
                         "Введите @ник...", "Создать аккаунт", self.submit_nick, back="password"),
        }
        for step in self.steps.values():
            self.sm.add_widget(step)
        self.add_widget(self.sm)

    def go(self, name, forward=True):
        self.sm.transition.direction = "left" if forward else "right"
        self.sm.current = name

    def go_back(self):
        back = self.steps[self.sm.current].back
        if back:
            self.go(back, forward=False)
        return bool(back)

    def submit_email(self, text):
        email = text.strip().lower()
        error = check_email(email)
        if error:
            return error
        if email != self.email:
            for name in ("login", "password", "nick"):
                self.steps[name].field.text = ""
        self.email = email
        if self.db.email_exists(email):
            self.steps["login"].subtitle.text = f"Введите пароль для {email}"
            self.go("login")
        else:
            self.go("password")

    def submit_login(self, password):
        user_id = self.db.verify(self.email, password)
        if user_id is None:
            return "Неверный пароль"
        self.finish(user_id)

    def submit_password(self, password):
        error = check_password(password)
        if error:
            return error
        self.password = password
        self.go("nick")

    def submit_nick(self, text):
        nick = text.strip().lstrip("@")
        error = check_nick(nick)
        if error:
            return error
        if self.db.nick_exists(nick):
            return f"Ник @{nick} уже занят"
        user_id = self.db.create_user(self.email, self.password, nick)
        if user_id is None:
            return "Эта почта или ник уже заняты"
        self.finish(user_id)

    def finish(self, user_id):
        self.password = ""
        self.db.start_session(user_id)
        self.on_login()
