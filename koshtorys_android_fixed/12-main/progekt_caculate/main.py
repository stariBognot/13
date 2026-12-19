from kivy.app import App
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.screenmanager import ScreenManager, CardTransition
from kivy.utils import platform
from database import DatabaseManager
from screens import MainScreen, MaterialsScreen, CalculationScreen
from safe_area import SafeArea
from widgets import BG

Window.clearcolor = BG
Window.softinput_mode = 'below_target'  # клавіатура не закриває поле вводу
if platform not in ('android', 'ios'):
    Window.size = (dp(450), dp(750))


class ProjectEstimatorApp(App):
    def build(self):
        self.title = "Калькулятор кошторисів"
        db = DatabaseManager()
        self.sm = ScreenManager(transition=CardTransition(duration=0.25))
        self.sm.add_widget(MainScreen(db, name='main'))
        self.sm.add_widget(MaterialsScreen(db, name='materials'))
        self.sm.add_widget(CalculationScreen(db, name='calculation'))
        Window.bind(on_keyboard=self.on_key)
        # SafeArea відступає від статус-бару та кнопок навігації Android 15+
        root = SafeArea()
        root.add_widget(self.sm)
        return root

    def on_key(self, window, key, *args):
        # 27 = кнопка «Назад» на Android / Esc на ПК: той самий крок назад, що й стрілка
        if key == 27 and self.sm.current != 'main':
            self.sm.current_screen.go_back()
            return True
        return False


if __name__ == '__main__':
    ProjectEstimatorApp().run()
