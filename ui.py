"""Оформление loposter: цвета, кнопки, поля, иконки и сетка картинок."""
import os

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Ellipse, Line, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.properties import ListProperty, NumericProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

BG = (0.055, 0.055, 0.067, 1)
SURFACE = (0.11, 0.11, 0.133, 1)
FIELD = (0.14, 0.14, 0.17, 1)
ACCENT = (1.0, 0.27, 0.40, 1)       # коралловый цвет loposter
VIOLET = (0.55, 0.36, 0.96, 1)
WHITE = (1, 1, 1, 1)
MUTED = (0.62, 0.62, 0.68, 1)
ERROR = (1, 0.50, 0.50, 1)


def rounded_bg(widget, color, radius):
    """Скруглённый фон, который следует за размером виджета."""
    with widget.canvas.before:
        col = Color(*color)
        rect = RoundedRectangle(pos=widget.pos, size=widget.size, radius=[dp(radius)])

    def update(*_):
        rect.pos, rect.size = widget.pos, widget.size

    widget.bind(pos=update, size=update)
    return col


class Text(Label):
    """Текст с переносом строк; высота подстраивается сама."""

    def __init__(self, text="", size=15, color=WHITE, bold=False, **kw):
        kw.setdefault("halign", "center")
        super().__init__(text=text, font_size=sp(size), color=color, bold=bold,
                         size_hint_y=None, **kw)
        self.height = dp(18)
        self.bind(width=lambda *_: setattr(self, "text_size", (self.width, None)),
                  texture_size=lambda *_: setattr(self, "height", self.texture_size[1]))


class Link(ButtonBehavior, Text):
    def __init__(self, text, size=15, color=WHITE, **kw):
        super().__init__(text=text, size=size, color=color, **kw)


class PillButton(ButtonBehavior, Label):
    fill = ListProperty(ACCENT)

    def __init__(self, text, fill=ACCENT, **kw):
        kw.setdefault("size_hint_y", None)
        kw.setdefault("height", dp(52))
        super().__init__(text=text, font_size=sp(16), bold=True, color=WHITE, **kw)
        self._color = rounded_bg(self, fill, 26)
        self.fill = fill
        self.bind(fill=lambda *_: setattr(self._color, "rgba", self.fill))

    def on_press(self):
        Animation.cancel_all(self, "opacity")
        Animation(opacity=0.6, d=0.06).start(self)

    def on_release(self):
        Animation(opacity=1, d=0.2).start(self)


class Field(TextInput):
    """Поле ввода: подсказка «Введите…» печатается сама, активное поле светится."""

    glow = NumericProperty(0)

    def __init__(self, hint, **kw):
        kw.setdefault("size_hint_y", None)
        super().__init__(multiline=False, write_tab=False, height=dp(56), font_size=sp(16),
                         background_normal="", background_active="",
                         background_color=(0, 0, 0, 0), foreground_color=WHITE,
                         hint_text_color=MUTED, cursor_color=ACCENT, cursor_width=dp(2), **kw)
        self.full_hint = hint
        self._step = 0
        rounded_bg(self, FIELD, 20)
        # Фон меняет текущий цвет рисования, поэтому возвращаем цвет текста
        with self.canvas.before:
            self._ink = Color(*MUTED)
        with self.canvas.after:
            self._border_color = Color(*ACCENT[:3], 0)
            self._border = Line(width=dp(1.4))
        self.bind(size=self._layout, pos=self._layout, font_size=self._layout,
                  line_height=self._layout,
                  text=self._paint, glow=self._shine)
        self._layout()
        Clock.schedule_interval(self._type_hint, 0.09)

    def _type_hint(self, *_):
        if self.text or not self.get_root_window():
            return
        # печатаем по буквам, потом пауза и всё сначала
        self._step = (self._step + 1) % (len(self.full_hint) + 18)
        shown = self.full_hint[:self._step]
        self.hint_text = shown + ("|" if self._step < len(self.full_hint) else "")
        self._paint()

    def _paint(self, *_):
        self._ink.rgba = self.foreground_color if self.text else self.hint_text_color

    def _layout(self, *_):
        self.padding = [dp(20), max((self.height - self.line_height) / 2, 0)]
        self._border.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(20))

    def _shine(self, *_):
        self._border_color.a = self.glow

    def on_focus(self, _, focused):
        Animation.cancel_all(self, "glow")
        Animation(glow=1 if focused else 0, d=0.25).start(self)

    def on_touch_up(self, touch):
        result = super().on_touch_up(touch)
        # Принудительно включаем ввод после клика по полю (нужно на Windows)
        if self.collide_point(*touch.pos):
            Clock.schedule_once(lambda *_: setattr(self, "focus", True), 0.1)
        return result


class Gap(Widget):
    def __init__(self, h, **kw):
        super().__init__(size_hint_y=None, height=dp(h), **kw)


class Logo(Widget):
    """Знак loposter: две карточки и буква L."""

    def __init__(self, **kw):
        super().__init__(size_hint_y=None, height=dp(96), **kw)
        with self.canvas:
            Color(*VIOLET)
            back = RoundedRectangle(radius=[dp(22)])
            Color(*ACCENT)
            front = RoundedRectangle(radius=[dp(22)])
        letter = Label(text="L", font_size=sp(40), bold=True, size=(dp(72), dp(72)))
        self.add_widget(letter)

        def update(*_):
            x, y = self.center_x - dp(36), self.center_y - dp(36)
            back.size = front.size = (dp(72), dp(72))
            back.pos = (x + dp(10), y + dp(8))
            front.pos = letter.pos = (x - dp(4), y - dp(4))

        self.bind(pos=update, size=update)


class Icon(Widget):
    """Иконка меню, нарисованная линиями: home, add, profile."""

    color = ListProperty(MUTED)

    def __init__(self, kind, **kw):
        super().__init__(size_hint=(None, None), size=(dp(26), dp(26)), **kw)
        self.kind = kind
        self.bind(pos=self.draw, size=self.draw, color=self.draw)

    def draw(self, *_):
        u = self.width / 24.0

        def pts(*values):
            return [(self.x if i % 2 == 0 else self.y) + v * u for i, v in enumerate(values)]

        self.canvas.clear()
        with self.canvas:
            Color(*self.color)
            w = dp(1.5)
            if self.kind == "home":
                Line(points=pts(3, 11, 12, 20.5, 21, 11), width=w, cap="round", joint="round")
                Line(points=pts(5, 12.5, 5, 3, 19, 3, 19, 12.5), width=w, cap="round", joint="round")
                Line(points=pts(10, 3, 10, 9, 14, 9, 14, 3), width=w, joint="round")
            elif self.kind == "add":
                Line(rounded_rectangle=(*pts(3, 3), 18 * u, 18 * u, 6 * u), width=w)
                Line(points=pts(12, 8, 12, 16), width=w, cap="round")
                Line(points=pts(8, 12, 16, 12), width=w, cap="round")
            else:
                Line(circle=(*pts(12, 16), 4.5 * u), width=w)
                Line(bezier=pts(4, 3, 4, 12.5, 20, 12.5, 20, 3), width=w, cap="round")


def load_texture(path, ratio=None):
    """Текстура картинки; ratio (высота/ширина) обрезает по центру."""
    if not path or not os.path.exists(path):
        return None
    try:
        texture = CoreImage(path).texture
    except Exception:  # повреждённый файл не должен ронять приложение
        return None
    if ratio:
        w, h = texture.size
        if h / w > ratio:
            new_h = int(w * ratio)
            texture = texture.get_region(0, (h - new_h) // 2, w, new_h)
        else:
            new_w = int(h / ratio)
            texture = texture.get_region((w - new_w) // 2, 0, new_w, h)
    return texture


class Picture(ButtonBehavior, Widget):
    """Скруглённая картинка, высота считается по ширине."""

    def __init__(self, path, radius=18, crop=True, **kw):
        super().__init__(size_hint_y=None, **kw)
        texture = load_texture(path)
        self.ratio = texture.height / texture.width if texture else 1.0
        if crop:  # слишком вытянутые картинки в ленте подрезаем
            limited = min(max(self.ratio, 0.65), 1.7)
            if limited != self.ratio:
                self.ratio = limited
                texture = load_texture(path, limited)
        with self.canvas:
            Color(*(WHITE if texture else FIELD))
            self.rect = RoundedRectangle(texture=texture, radius=[dp(radius)])
        self.bind(pos=self.update, size=self.update, width=self.resize)
        self.resize()

    def resize(self, *_):
        self.height = self.width * self.ratio

    def update(self, *_):
        self.rect.pos, self.rect.size = self.pos, self.size


class Avatar(ButtonBehavior, Widget):
    """Круглая аватарка; без картинки показывает первую букву ника."""

    def __init__(self, side=112, **kw):
        super().__init__(size_hint=(None, None), size=(dp(side), dp(side)), **kw)
        self.texture = None
        self.letter = Label(font_size=sp(side * 0.4), bold=True)
        self.add_widget(self.letter)
        self.bind(pos=self.draw, size=self.draw)

    def show(self, path, nick):
        self.texture = load_texture(path, 1.0)
        self.letter.text = "" if self.texture else nick[:1].upper()
        self.draw()

    def draw(self, *_):
        self.letter.pos, self.letter.size = self.pos, self.size
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*(WHITE if self.texture else VIOLET))
            Ellipse(pos=self.pos, size=self.size, texture=self.texture)


class Masonry(BoxLayout):
    """Две колонки разной высоты, как лента пинов."""

    def __init__(self, **kw):
        super().__init__(size_hint_y=None, spacing=dp(10), **kw)
        self.columns = []
        for _ in range(2):
            column = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(12),
                               pos_hint={"top": 1})
            column.bind(minimum_height=column.setter("height"), height=self._fit)
            self.columns.append(column)
            self.add_widget(column)

    def _fit(self, *_):
        self.height = max(c.height for c in self.columns)

    def fill(self, posts, folder, on_open):
        for column in self.columns:
            column.clear_widgets()
        heights = [0, 0]
        for post in posts:
            card = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4))
            card.bind(minimum_height=card.setter("height"))
            picture = Picture(os.path.join(folder, "thumb_" + post["filename"]))
            picture.bind(on_release=lambda _, p=post: on_open(p))
            card.add_widget(picture)
            if post["title"]:
                card.add_widget(Text(post["title"], 13, halign="left", shorten=True,
                                     max_lines=1, padding=[dp(6), 0]))
            i = heights.index(min(heights))
            heights[i] += picture.ratio + (0.15 if post["title"] else 0)
            self.columns[i].add_widget(card)


class Scroll(ScrollView):
    """Вертикальная прокрутка с колонкой внутри (self.box)."""

    def __init__(self, padding=(14, 18), **kw):
        super().__init__(do_scroll_x=False, bar_width=0, scroll_wheel_distance=dp(60), **kw)
        self.box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(12),
                             padding=[dp(padding[0]), dp(padding[1])])
        self.box.bind(minimum_height=self.box.setter("height"))
        self.add_widget(self.box)
