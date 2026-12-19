"""Безпечна зона екрана для Android 15+.

Починаючи з Android 15 застосунки з targetSdk 35 (див. android.api у buildozer.spec)
малюються на весь екран, ПІД статус-баром і кнопками навігації. Kivy цього не знає,
тому нижній ряд кнопок опинявся під системними кнопками. SafeArea читає розміри
системних панелей і додає відповідні відступи навколо всього застосунку.
На старіших Android і на ПК відступи нульові, тож там нічого не змінюється.
"""
from kivy.clock import Clock
from kivy.graphics import Color, Rectangle
from kivy.logger import Logger
from kivy.uix.boxlayout import BoxLayout
from kivy.utils import platform
from widgets import BLUE

_android = {}
_warned = False


def read_insets():
    """(ліво, верх, право, низ) у пікселях або None, якщо система ще не повідомила їх."""
    global _warned
    if platform != 'android':
        return (0, 0, 0, 0)
    try:
        if not _android:
            from jnius import autoclass
            activity = autoclass('org.kivy.android.PythonActivity').mActivity
            sdk = autoclass('android.os.Build$VERSION').SDK_INT
            target = activity.getApplicationInfo().targetSdkVersion
            _android.update(
                activity=activity,
                types=autoclass('android.view.WindowInsets$Type'),
                # примусовий «на весь екран» діє лише на Android 15+ з targetSdk 35+
                enabled=sdk >= 35 and target >= 35)
        if not _android['enabled']:
            return (0, 0, 0, 0)
        window_insets = _android['activity'].getWindow().getDecorView().getRootWindowInsets()
        if window_insets is None:  # вікно ще не підключене
            return None
        types = _android['types']
        bars = window_insets.getInsets(types.systemBars() | types.displayCutout())
        return (bars.left, bars.top, bars.right, bars.bottom)
    except Exception as error:
        if not _warned:  # пишемо в лог один раз, а не кожні пів секунди
            _warned = True
            Logger.warning(f"SafeArea: не вдалося прочитати відступи: {error!r}")
        return (0, 0, 0, 0)


class SafeArea(BoxLayout):
    """Контейнер, що відступає від статус-бару й кнопок навігації Android.
    Зону під статус-баром фарбуємо в колір шапки, щоб вона виглядала її продовженням."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.insets = (0, 0, 0, 0)
        with self.canvas.before:
            Color(*BLUE)
            self.top_bar = Rectangle()
        self.bind(pos=self.draw, size=self.draw)
        # опитуємо раз на пів секунди: відступи з'являються не одразу, а ще можуть
        # змінитися, якщо людина перемкне навігацію (жести ↔ кнопки)
        Clock.schedule_interval(self.refresh, 0.5)
        self.refresh()

    def refresh(self, *args):
        insets = read_insets()
        if insets is None or insets == self.insets:
            return
        self.insets = insets
        left, top, right, bottom = insets
        self.padding = [left, top, right, bottom]
        self.draw()

    def draw(self, *args):
        top = self.insets[1]
        self.top_bar.pos = (self.x, self.top - top)
        self.top_bar.size = (self.width, top)
