from kivy.clock import Clock
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp
from kivy.properties import BooleanProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

DARK = (0.12, 0.13, 0.16, 1)
MUTED = (0.45, 0.47, 0.52, 1)
BLUE = (0.15, 0.45, 0.9, 1)
NAVY = (0.08, 0.26, 0.58, 1)  # темно-синій: той самий відтінок, що BLUE, але глибший
RED = (0.85, 0.2, 0.2, 1)
GREEN = (0.1, 0.6, 0.2, 1)
WHITE = (1, 1, 1, 1)
BG = (0.95, 0.96, 0.98, 1)
FIELD = (0.93, 0.94, 0.97, 1)


def paint(widget, color, radius=8, shadow=False):
    """Закруглений фон (з легкою тінню), який рухається разом із віджетом."""
    with widget.canvas.before:
        if shadow:
            Color(0, 0, 0, 0.07)
            shade = RoundedRectangle(pos=(widget.x, widget.y - dp(2)), size=widget.size,
                                     radius=[dp(radius)])
        col = Color(*color)
        rect = RoundedRectangle(pos=widget.pos, size=widget.size, radius=[dp(radius)])

    def update(*args):
        rect.pos, rect.size = widget.pos, widget.size
        if shadow:
            shade.pos, shade.size = (widget.x, widget.y - dp(2)), widget.size

    widget.bind(pos=update, size=update)
    return col


def shadow_under(widget):
    """Тінь ПІД полем вводу: вставляємо на початок canvas.before, щоб не перекривати текст."""
    color = Color(0, 0, 0, 0.08)
    rect = RoundedRectangle(pos=(widget.x, widget.y - dp(2)), size=widget.size, radius=[dp(8)])
    widget.canvas.before.insert(0, rect)
    widget.canvas.before.insert(0, color)
    widget.bind(pos=lambda w, v: setattr(rect, 'pos', (v[0], v[1] - dp(2))),
                size=lambda w, v: setattr(rect, 'size', v))


def card(**kw):
    """Біла картка з тінню."""
    box = BoxLayout(**kw)
    paint(box, WHITE, shadow=True)
    return box


def text_label(text, **kw):
    kw.setdefault('color', DARK)
    kw.setdefault('halign', 'left')
    label = Label(text=text, valign='middle', **kw)
    label.bind(size=label.setter('text_size'))
    return label


class ModernTextInput(TextInput):
    def __init__(self, numeric=False, inside=False, **kw):
        """inside=True — поле всередині картки (сірий фон), інакше біле з тінню."""
        self.numeric = numeric
        self.max_len = 12 if numeric else 60
        base = dict(multiline=False, size_hint_y=None, height=dp(46), font_size='15sp',
                    padding=[dp(12), dp(12)], background_normal='', background_active='',
                    background_color=FIELD if inside else WHITE, foreground_color=DARK,
                    disabled_foreground_color=DARK, hint_text_color=(0.55, 0.57, 0.62, 1),
                    selection_color=(0.15, 0.45, 0.9, 0.3), cursor_color=BLUE, write_tab=False)
        base.update(kw)
        super().__init__(**base)
        if not inside:
            shadow_under(self)
        # вертикально центруємо текст за реальною висотою рядка: на телефонах з великим
        # шрифтом чи щільністю текст інакше виходив за межі поля й був невидимий
        self.bind(height=self.center_text, line_height=self.center_text)
        self.center_text()
        if numeric:  # при натисканні виділяємо число, щоб одразу вводити нове
            self.bind(focus=lambda i, on: on and Clock.schedule_once(lambda dt: self.select_all()))

    def center_text(self, *args):
        pad = max((self.height - self.line_height) / 2, 0)
        self.padding = [dp(12), pad, dp(12), pad]

    def insert_text(self, substring, from_undo=False):
        if self.numeric:
            substring = ''.join(ch for ch in substring if ch in '0123456789.,')
        substring = substring[:max(self.max_len - len(self.text), 0)]
        return super().insert_text(substring, from_undo=from_undo)


class ModernButton(Button):
    def __init__(self, color_bg=BLUE, **kw):
        base = dict(size_hint_y=None, height=dp(48), font_size='15sp', bold=True,
                    background_normal='', background_down='', background_color=(0, 0, 0, 0))
        base.update(kw)
        super().__init__(**base)
        col = paint(self, color_bg, radius=10)
        dark = [c * 0.8 for c in color_bg[:3]] + [1]
        self.bind(state=lambda w, s: setattr(col, 'rgba', dark if s == 'down' else color_bg))


class FlatButton(Button):
    def __init__(self, **kw):
        base = dict(size_hint_y=None, height=dp(44), font_size='15sp', bold=True, color=BLUE,
                    background_normal='', background_down='', background_color=(0, 0, 0, 0))
        base.update(kw)
        super().__init__(**base)


class ArrowButton(ButtonBehavior, Widget):
    """Біла стрілка ← або →, намальована лініями (не залежить від шрифту)."""

    def __init__(self, direction='left', **kw):
        self.direction = direction
        super().__init__(size_hint=(None, None), size=(dp(48), dp(48)), **kw)
        self.bind(pos=self.draw, size=self.draw, state=self.draw, disabled=self.draw)
        self.draw()

    def draw(self, *args):
        self.canvas.clear()
        cx, cy = self.center
        s, h = dp(10), dp(7.5)
        sign = -1 if self.direction == 'left' else 1
        tip = cx + sign * s
        with self.canvas:
            if self.state == 'down' and not self.disabled:
                Color(1, 1, 1, 0.25)
                Ellipse(pos=(cx - dp(22), cy - dp(22)), size=(dp(44), dp(44)))
            Color(1, 1, 1, 0.3 if self.disabled else 1)
            Line(points=[cx - sign * s, cy, tip, cy], width=dp(1.8), cap='round')
            Line(points=[tip - sign * h, cy + h, tip, cy, tip - sign * h, cy - h],
                 width=dp(1.8), cap='round', joint='round')


class StepDots(Widget):
    """Крапки «крок 1 / 2 / 3»."""

    def __init__(self, step, total=3, **kw):
        self.step, self.total = step, total
        super().__init__(size_hint_y=None, height=dp(12), **kw)
        self.bind(pos=self.draw, size=self.draw)

    def draw(self, *args):
        self.canvas.clear()
        with self.canvas:
            for i in range(self.total):
                current = i + 1 == self.step
                d = dp(9) if current else dp(6)
                x = self.center_x + (i - (self.total - 1) / 2) * dp(16)
                Color(1, 1, 1, 1 if current else 0.45)
                Ellipse(pos=(x - d / 2, self.center_y - d / 2), size=(d, d))


class Header(BoxLayout):
    """Синя шапка: стрілка назад, заголовок з кроками, стрілка вперед."""

    def __init__(self, title, step, on_back, on_forward, **kw):
        super().__init__(size_hint_y=None, height=dp(66), padding=[dp(6), dp(4)],
                         spacing=dp(4), **kw)
        with self.canvas.before:
            Color(*BLUE)
            bg = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=lambda w, v: setattr(bg, 'pos', v),
                  size=lambda w, v: setattr(bg, 'size', v))
        self.back = ArrowButton('left', pos_hint={'center_y': .5},
                                on_release=lambda *a: on_back())
        self.forward = ArrowButton('right', pos_hint={'center_y': .5},
                                   on_release=lambda *a: on_forward())
        middle = BoxLayout(orientation='vertical', spacing=dp(2))
        self.title = text_label(title, color=WHITE, bold=True, font_size='18sp',
                                halign='center', shorten=True, shorten_from='right')
        middle.add_widget(self.title)
        middle.add_widget(StepDots(step))
        for w in (self.back, middle, self.forward):
            self.add_widget(w)

    def set_title(self, text):
        self.title.text = text

    def set_nav(self, back, forward):
        self.back.disabled = not back
        self.forward.disabled = not forward


class ModernCheckbox(ButtonBehavior, BoxLayout):
    active = BooleanProperty(False)

    def __init__(self, text, **kw):
        super().__init__(size_hint_y=None, height=dp(50), spacing=dp(12),
                         padding=[dp(14), 0], **kw)
        paint(self, WHITE, shadow=True)
        self.box = Widget(size_hint=(None, None), size=(dp(24), dp(24)), pos_hint={'center_y': .5})
        self.add_widget(self.box)
        self.add_widget(text_label(text, font_size='15sp', shorten=True))
        self.box.bind(pos=self.render_box)
        self.bind(active=self.render_box)
        self.render_box()

    def render_box(self, *args):
        self.box.canvas.clear()
        with self.box.canvas:
            Color(*(BLUE if self.active else (0.75, 0.75, 0.78, 1)))
            RoundedRectangle(pos=self.box.pos, size=self.box.size, radius=[dp(6)])
            Color(1, 1, 1, 1)
            m = dp(7) if self.active else dp(2)
            RoundedRectangle(pos=(self.box.x + m, self.box.y + m),
                             size=(self.box.width - 2 * m, self.box.height - 2 * m), radius=[dp(2)])

    def on_release(self):
        self.active = not self.active


def make_popup(title, content, height=dp(210)):
    return Popup(title=title, content=content, size_hint=(0.9, None), height=height,
                 title_color=DARK, title_size='17sp', separator_color=BLUE,
                 background='', background_color=(1, 1, 1, 1))


def message(text, on_yes=None, yes_text="ОК"):
    """Повідомлення; якщо є on_yes, то запит на підтвердження."""
    content = BoxLayout(orientation='vertical', spacing=dp(10), padding=dp(10))
    content.add_widget(text_label(text, halign='center'))
    buttons = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(10))
    content.add_widget(buttons)
    popup = make_popup("Увага" if on_yes else "Інфо", content)
    if on_yes:
        buttons.add_widget(FlatButton(text="Скасувати", on_release=popup.dismiss))
    ok = ModernButton(text=yes_text)
    ok.bind(on_release=lambda *a: (popup.dismiss(), on_yes and on_yes()))
    buttons.add_widget(ok)
    popup.open()
