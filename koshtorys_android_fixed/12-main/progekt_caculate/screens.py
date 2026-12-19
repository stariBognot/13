import math
import os
import re
import shutil
import time
from kivy.app import App
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen
from kivy.uix.scrollview import ScrollView
from kivy.utils import escape_markup, platform
from gallery import save_to_gallery
from widgets import (ModernTextInput, ModernButton, ModernCheckbox, FlatButton, Header,
                     RED, DARK, GREEN, NAVY, MUTED, WHITE, paint, card, text_label, make_popup,
                     message)


def to_float(text):
    try:
        value = float(text.replace(',', '.').replace(' ', ''))
    except ValueError:
        return 0.0
    return value if math.isfinite(value) and value > 0 else 0.0


def number_text(value):
    return f"{value:.3f}".rstrip('0').rstrip('.') if value else ""


def money(value):
    return f"{value:,.2f}".replace(",", " ") + " грн"


def total_label(amount):
    """Адаптивний підсумок для скріншота: сума окремим великим блоком.

    Не використовуємо markup в одному довгому Label: на вузьких екранах Kivy
    переносив частину рядка на другий рядок, який обрізався фіксованою висотою.
    """
    size = 25 if len(amount) <= 14 else 22 if len(amount) <= 17 else 19 if len(amount) <= 20 else 16
    result = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(60),
                       spacing=dp(5), padding=[dp(4), 0])
    caption = text_label("Загальна сума:", font_size='14sp', bold=True,
                         color=GREEN, halign='right', size_hint_x=.38,
                         shorten=True)
    value = text_label(amount, font_size=f'{size}sp', bold=True,
                       color=GREEN, halign='left', size_hint_x=.62,
                       shorten=True)
    result.add_widget(caption)
    result.add_widget(value)
    return result


def row(height=46, **kw):
    return BoxLayout(size_hint_y=None, height=dp(height), spacing=dp(8), **kw)


def scroll_list():
    grid = GridLayout(cols=1, spacing=dp(10), size_hint_y=None, padding=[0, 0, 0, dp(4)])
    grid.bind(minimum_height=grid.setter('height'))
    scroll = ScrollView(do_scroll_x=False)
    scroll.add_widget(grid)
    return scroll, grid


class BaseScreen(Screen):
    """Шапка зі стрілками «назад/вперед» + тіло екрана (self.layout)."""

    def __init__(self, db, title, step, **kw):
        super().__init__(**kw)
        self.db = db
        root = BoxLayout(orientation='vertical')
        self.header = Header(title, step, lambda: self.go_back(), lambda: self.go_forward())
        self.layout = BoxLayout(orientation='vertical', padding=dp(12), spacing=dp(10))
        root.add_widget(self.header)
        root.add_widget(self.layout)
        self.add_widget(root)

    def go_to(self, screen, direction='left'):
        self.manager.transition.direction = direction
        self.manager.current = screen

    def go_back(self):
        pass

    def go_forward(self):
        pass


# ============ Крок 1: проєкти ============
class MainScreen(BaseScreen):
    def __init__(self, db, **kw):
        super().__init__(db, "Мої кошториси", 1, **kw)
        self.search = ModernTextInput(hint_text="Пошук проєктів...")
        self.search.bind(text=lambda *a: self.show_projects())
        scroll, self.list = scroll_list()
        for w in (self.search, scroll,
                  ModernButton(text="+ Новий об'єкт", on_release=self.create_popup)):
            self.layout.add_widget(w)

    def on_pre_enter(self):
        self.show_projects()
        # стрілка «вперед» працює, якщо є розпочатий, але не збережений проєкт
        # при запуску екран «materials» ще не доданий у ScreenManager
        has = self.manager.has_screen('materials')
        self.header.set_nav(False, has and self.manager.get_screen('materials').active)

    def go_forward(self):
        if self.manager.get_screen('materials').active:
            self.go_to('materials')

    def show_projects(self):
        self.list.clear_widgets()
        query = self.search.text.strip().casefold()
        found = [p for p in self.db.get_all_projects() if query in p["name"].casefold()]
        if not found:
            self.list.add_widget(text_label("Нічого не знайдено" if query else "Поки немає проєктів.\nНатисніть «+ Новий об'єкт»",
                                            halign='center', color=MUTED,
                                            size_hint_y=None, height=dp(80)))
        for p in found:
            line = row(66)
            paint(line, WHITE, shadow=True)
            btn = FlatButton(
                text=f"[b]{escape_markup(p['name'])}[/b]\n"
                     f"[color=2e7d32]{money(p['total_sum'])}[/color]",
                markup=True, color=DARK, height=dp(66), halign='left', valign='middle',
                shorten=True, padding=[dp(14), 0], bold=False)
            btn.bind(size=btn.setter('text_size'),
                     on_release=lambda w, pid=p["id"]: self.open_project(pid))
            delete = FlatButton(text="×", color=RED, font_size='26sp', height=dp(66),
                                size_hint_x=None, width=dp(50))
            delete.bind(on_release=lambda w, item=p: self.ask_delete(item))
            line.add_widget(btn)
            line.add_widget(delete)
            self.list.add_widget(line)

    def ask_delete(self, p):
        def delete():
            self.db.delete_project(p["id"])
            self.show_projects()
        message(f"Видалити «{p['name']}»?", delete, "Видалити")

    def create_popup(self, *args):
        content = BoxLayout(orientation='vertical', spacing=dp(12), padding=dp(10))
        name = ModernTextInput(hint_text="Назва проєкту", inside=True)
        buttons = row(48)
        content.add_widget(name)
        content.add_widget(buttons)
        popup = make_popup("Новий проєкт", content)

        def create(*a):
            if name.text.strip():
                popup.dismiss()
                self.manager.get_screen('materials').start(name.text.strip())
                self.go_to('materials')

        name.bind(on_text_validate=create)
        buttons.add_widget(FlatButton(text="Скасувати", on_release=popup.dismiss))
        buttons.add_widget(ModernButton(text="Створити", on_release=create))
        popup.open()
        Clock.schedule_once(lambda dt: setattr(name, 'focus', True), 0.2)

    def open_project(self, project_id):
        self.manager.get_screen('materials').reset()
        self.manager.get_screen('calculation').load(project_id)
        self.go_to('calculation')


# ============ Крок 2: вибір матеріалів ============
class MaterialsScreen(BaseScreen):
    def __init__(self, db, **kw):
        super().__init__(db, "Матеріали", 2, **kw)
        self.project_name, self.selected, self.prices = "", set(), {}
        self.active = False  # є розпочатий (не збережений) проєкт
        self.header.set_nav(True, True)
        self.search = ModernTextInput(hint_text="Пошук або свій матеріал...")
        self.search.bind(text=lambda *a: self.render())
        scroll, self.list = scroll_list()
        self.next_button = ModernButton(text="Далі", on_release=lambda *a: self.go_forward())
        for w in (self.search, scroll, self.next_button):
            self.layout.add_widget(w)

    def on_pre_enter(self):
        self.header.set_title(self.project_name)
        self.render()

    def reset(self):
        self.active = False
        self.project_name = ""
        self.selected.clear()
        self.prices = {}
        self.manager.get_screen('calculation').discard()

    def start(self, name):
        self.reset()
        self.active = True
        self.project_name = name
        self.prices = self.db.get_materials()
        self.search.text = ""

    def sync(self, name, items):
        """Повернення з кошторису на крок назад: зберігаємо вибір і власні матеріали."""
        if name:
            self.project_name = name
        self.selected = {i["name"] for i in items}
        for i in items:
            self.prices.setdefault(i["name"], i["price"])

    def render(self):
        self.list.clear_widgets()
        self.count()
        text = self.search.text.strip()
        query = text.casefold()
        if text and not any(n.casefold() == query for n in self.prices):
            self.list.add_widget(ModernButton(
                text=f"+ Додати свій матеріал «{text}»", color_bg=GREEN,
                on_release=lambda *a: self.add_custom(text)))
        for name in self.prices:
            if query in name.casefold():
                box = ModernCheckbox(name, active=name in self.selected)
                box.bind(active=lambda w, on, n=name: self.toggle(n, on))
                self.list.add_widget(box)

    def add_custom(self, name):
        self.prices.setdefault(name, 0)
        self.selected.add(name)
        self.search.text = ""  # оновить список

    def toggle(self, name, on):
        (self.selected.add if on else self.selected.discard)(name)
        self.count()

    def count(self):
        self.next_button.text = f"Далі ({len(self.selected)})  →"

    def go_back(self):
        self.go_to('main', 'right')

    def go_forward(self):
        calc = self.manager.get_screen('calculation')
        # кількість і ціни, які вже ввели в кошторисі, не губляться
        old = {i["name"]: i for i in calc.data()} if calc.from_materials else {}
        items = [old.get(n) or {"name": n, "quantity": 0, "price": p}
                 for n, p in self.prices.items() if n in self.selected]
        calc.show(self.project_name, items, from_materials=True)
        self.go_to('calculation')


# ============ Крок 3: кошторис ============
class CalculationItem(BoxLayout):
    def __init__(self, item, on_change, on_delete, **kw):
        # Трохи компактніша картка: більше позицій поміщається на скріншоті.
        super().__init__(orientation='vertical', size_hint_y=None, height=dp(90),
                         padding=[dp(10), dp(4)], spacing=dp(2), **kw)
        paint(self, WHITE, shadow=True)
        self.name = item["name"]
        head = row(30)
        head.add_widget(text_label(self.name, bold=True, shorten=True, font_size='16sp'))
        self.delete_btn = FlatButton(text="×", color=RED, font_size='23sp', height=dp(30),
                                     size_hint_x=None, width=dp(36),
                                     on_release=lambda *a: on_delete(self))
        head.add_widget(self.delete_btn)
        line = self.line = row(40)
        self.export_line = None  # окремий рядок для скріншота, див. set_export
        self.qty = ModernTextInput(text=number_text(item["quantity"]), hint_text="Кількість",
                                   input_type='number', numeric=True, inside=True,
                                   font_size='14sp', size_hint_x=.34)
        self.price = ModernTextInput(text=number_text(item["price"]), hint_text="Ціна",
                                     input_type='number', numeric=True, inside=True,
                                     font_size='14sp', size_hint_x=.28)
        self.result = text_label("", color=GREEN, bold=True, halign='right', size_hint_x=.34)
        for w in (self.qty, text_label("×", size_hint_x=.04, halign='center', color=MUTED),
                  self.price, self.result):
            line.add_widget(w)
        self.add_widget(head)
        self.add_widget(line)
        self.update()
        self.qty.bind(text=lambda *a: (self.update(), on_change()))
        self.price.bind(text=lambda *a: (self.update(), on_change()))

    def set_export(self, on):
        """Для скріншота: ховаємо червоний хрестик, а поля вводу (із сірим фоном)
        замінюємо чистим рядком «кількість × ціна грн = сума грн»."""
        self.delete_btn.opacity = 0 if on else 1
        self.delete_btn.disabled = on
        if on and self.export_line is None:
            self.qty.focus = self.price.focus = False
            self.export_line = self.make_export_line()
            self.remove_widget(self.line)
            self.add_widget(self.export_line)
        elif not on and self.export_line is not None:
            self.remove_widget(self.export_line)
            self.add_widget(self.line)
            self.export_line = None

    def make_export_line(self):
        d = self.data()
        qty = number_text(d["quantity"]) or "0"
        price = f"{number_text(d['price']) or '0'} грн"
        total = f"{d['item_sum']:.2f} грн"
        # Усі п'ять частин ділять доступну ширину картки. Раніше qty + price
        # займали 100%, а знаки та результат додавалися поверх цієї ширини.
        count = len(qty) + len(price) + len(total)
        size = 15 if count <= 20 else 13 if count <= 26 else 11
        line = row(40, spacing=dp(3))
        line.add_widget(text_label(qty, font_size=f'{size}sp', halign='left', size_hint_x=.18))
        line.add_widget(text_label("×", font_size=f'{size}sp', color=MUTED,
                                   halign='center', size_hint_x=.06))
        line.add_widget(text_label(price, font_size=f'{size}sp', halign='center',
                                   size_hint_x=.27, shorten=True))
        line.add_widget(text_label("=", font_size=f'{size}sp', bold=True, halign='center',
                                   size_hint_x=.06))
        line.add_widget(text_label(total, color=NAVY, bold=True,
                                   font_size=f'{size + 1}sp', halign='right',
                                   size_hint_x=.43, shorten=True))
        return line

    def data(self):
        q, p = to_float(self.qty.text), to_float(self.price.text)
        return {"name": self.name, "quantity": q, "price": p, "item_sum": q * p}

    def update(self):
        self.result.text = f"{self.data()['item_sum']:.2f}"


class CalculationScreen(BaseScreen):
    def __init__(self, db, **kw):
        super().__init__(db, "Кошторис", 3, **kw)
        self.project_id, self.saved_state = None, None
        self.from_materials = False  # прийшли з кроку 2 → стрілка назад веде туди
        self.header.set_nav(True, False)

        self.name_input = ModernTextInput(hint_text="Назва проєкту")  # назву можна змінити
        self.scroll, self.items = scroll_list()

        add = card(size_hint_y=None, height=dp(62), padding=dp(8), spacing=dp(8))
        self.new_name = ModernTextInput(hint_text="Свій матеріал...", inside=True)
        self.new_name.bind(on_text_validate=self.add_item)
        add.add_widget(self.new_name)
        add.add_widget(ModernButton(text="+ Додати", size_hint_x=None, width=dp(104),
                                    height=dp(46), on_release=self.add_item))

        total_card = card(size_hint_y=None, height=dp(50), padding=[dp(14), 0])
        self.total = text_label("", bold=True, font_size='18sp', halign='right', color=GREEN)
        total_card.add_widget(self.total)

        bottom = row(48)
        bottom.add_widget(ModernButton(text="Скрін", color_bg=(0.45, 0.5, 0.62, 1),
                                       size_hint_x=.3, on_release=self.screenshot))
        bottom.add_widget(ModernButton(text="Зберегти", on_release=self.save))

        for w in (self.name_input, self.scroll, add, total_card, bottom):
            self.layout.add_widget(w)

    def discard(self):
        self.items.clear_widgets()
        self.project_id, self.saved_state, self.from_materials = None, None, False

    def show(self, name, items, project_id=None, from_materials=False):
        self.project_id = project_id
        self.from_materials = from_materials
        self.name_input.text = name
        self.new_name.text = ""
        self.items.clear_widgets()
        for item in items:
            self.append(item)
        self.update_total()
        self.saved_state = self.state() if project_id else None

    def load(self, project_id):
        data = self.db.get_project_details(project_id)
        if data:
            self.show(data["name"], data["items"], project_id)

    def append(self, item):
        self.items.add_widget(CalculationItem(item, self.update_total, self.delete_item))

    def add_item(self, *args):
        name = self.new_name.text.strip()
        if not name:
            return
        if any(w.name.casefold() == name.casefold() for w in self.items.children):
            return message("Такий матеріал уже є в списку")
        price = self.db.get_materials().get(name, 0)
        self.append({"name": name, "quantity": 0, "price": price})
        self.new_name.text = ""
        self.update_total()
        Clock.schedule_once(lambda dt: setattr(self.scroll, 'scroll_y', 0), 0.1)

    def delete_item(self, widget):
        def delete():
            self.items.remove_widget(widget)
            self.update_total()
        message(f"Прибрати «{widget.name}»?", delete, "Прибрати")

    def data(self):
        # children у Kivy йдуть у зворотному порядку
        return [w.data() for w in reversed(self.items.children)]

    def state(self):
        return self.name_input.text, self.data()

    def update_total(self):
        self.total.text = f"Загальна сума: {money(sum(i['item_sum'] for i in self.data()))}"

    def go_back(self):
        if self.from_materials:  # рівно на 1 крок назад — до вибору матеріалів
            self.manager.get_screen('materials').sync(self.name_input.text.strip(), self.data())
            self.go_to('materials', 'right')
        elif self.state() == self.saved_state:
            self.go_to('main', 'right')
        else:
            message("Вийти без збереження?", lambda: self.go_to('main', 'right'), "Вийти")

    def save(self, *args):
        name = self.name_input.text.strip()
        if not name:
            return message("Введіть назву проєкту")
        self.db.save_project(name, self.data(), self.project_id)
        self.manager.get_screen('materials').reset()
        self.go_to('main', 'right')

    # ---------- скріншот ----------
    def screenshot(self, *args):
        if self.items.parent is not self.scroll:
            return  # скріншот уже створюється
        page = BoxLayout(orientation='vertical', size_hint=(None, None), width=self.width,
                         padding=dp(16), spacing=dp(10), x=self.width * 3)
        page.height = self.items.height + dp(156)
        paint(page, (0.97, 0.97, 0.98, 1), radius=0)
        page.add_widget(text_label(self.name_input.text, font_size='22sp', bold=True,
                                   halign='center', size_hint_y=None, height=dp(50)))
        for w in self.items.children:
            w.set_export(True)
        self.scroll.remove_widget(self.items)
        page.add_widget(self.items)
        page.add_widget(total_label(money(sum(i['item_sum'] for i in self.data()))))
        self.add_widget(page)
        Clock.schedule_once(lambda dt: self.export(page), 0.3)

    def export(self, page):
        folder = App.get_running_app().user_data_dir
        temp = os.path.join(folder, "screenshot.png")
        try:
            ok = page.export_to_png(temp)
        finally:  # повертаємо список на місце навіть після помилки
            for w in self.items.children:
                w.set_export(False)
            page.remove_widget(self.items)
            self.remove_widget(page)
            self.scroll.add_widget(self.items)
        if ok is False or not os.path.exists(temp):
            return message("Не вдалося створити зображення")
        safe = re.sub(r'[\\/:*?"<>|]', '_', self.name_input.text) or "проєкт"
        filename = f"Кошторис_{safe}_{int(time.time())}.png"
        if platform == 'android':
            def done(ok, info):
                if os.path.exists(temp):
                    os.remove(temp)  # не залишаємо копію кошторису
                message(info)
            save_to_gallery(temp, filename, done)
        else:
            self.save_dialog(temp, filename)

    def save_dialog(self, temp, filename):
        content = BoxLayout(orientation='vertical', spacing=dp(10), padding=dp(10))
        chooser = FileChooserListView(path=os.path.expanduser('~'), dirselect=True)
        paint(chooser, (0.2, 0.2, 0.2, 1))
        content.add_widget(chooser)
        popup = make_popup("Виберіть папку", content, height=self.height * 0.9)

        def save(*a):
            folder = chooser.selection[0] if chooser.selection else chooser.path
            if not os.path.isdir(folder):
                folder = chooser.path
            try:
                shutil.move(temp, os.path.join(folder, filename))
                popup.dismiss()
                message("Збережено!")
            except OSError:
                message("Не вдалося зберегти в цю папку")

        content.add_widget(ModernButton(text="Зберегти", on_release=save))
        popup.bind(on_dismiss=lambda *a: os.path.exists(temp) and os.remove(temp))
        popup.open()
