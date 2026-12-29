import json
import math
from pathlib import Path

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.slider import Slider
from kivy.uix.togglebutton import ToggleButton
from kivy.uix.widget import Widget

BG = (0.025, 0.018, 0.045, 1)
PANEL = (0.075, 0.045, 0.12, 1)
PURPLE = (0.62, 0.30, 1.0, 1)
PURPLE_DARK = (0.28, 0.12, 0.43, 1)
TEXT = (0.95, 0.92, 1.0, 1)
MUTED = (0.63, 0.58, 0.72, 1)

def label(text, size=14, color=TEXT, bold=False, align="left"):
    w = Label(text=text, font_size=f"{size}sp", color=color,
              bold=bold, halign=align, valign="middle",
              shorten=True, shorten_from="right")
    w.bind(size=lambda obj, val: setattr(obj, "text_size", val))
    return w

class Card(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.padding = dp(14)
        self.spacing = dp(8)
        with self.canvas.before:
            Color(*PANEL)
            self.rect = RoundedRectangle(pos=self.pos, size=self.size,
                                         radius=[dp(17)])
        self.bind(pos=self.sync, size=self.sync)

    def sync(self, *_):
        self.rect.pos = self.pos
        self.rect.size = self.size

class PurpleToggle(ToggleButton):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (None, None)
        self.size = (dp(66), dp(34))
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.color = TEXT
        self.font_size = "11sp"
        self.bold = True
        self.bind(state=self.refresh, pos=self.refresh, size=self.refresh)
        self.refresh()

    def refresh(self, *_):
        self.text = "ON" if self.state == "down" else "OFF"
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*(PURPLE if self.state == "down" else PURPLE_DARK))
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(17)])

class Radar(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.angle = 0.0
        self.speed = 0.75
        self.motion_enabled = True
        Clock.schedule_interval(self.draw, 1 / 24)

    def draw(self, dt):
        self.canvas.clear()
        if self.motion_enabled:
            self.angle = (self.angle + dt * self.speed) % (2 * math.pi)
        with self.canvas:
            cx, cy = self.center
            radius = min(self.width, self.height) * 0.43
            Color(0.24, 0.16, 0.34, 1)
            for scale in (1, 0.66, 0.33):
                Line(circle=(cx, cy, radius * scale), width=1)
            Line(points=[cx-radius, cy, cx+radius, cy], width=1)
            Line(points=[cx, cy-radius, cx, cy+radius], width=1)
            Color(*PURPLE)
            Line(points=[cx, cy,
                         cx + math.cos(self.angle)*radius,
                         cy + math.sin(self.angle)*radius], width=1.6)
            Color(0.82, 0.58, 1, 1)
            for x, y in ((-0.42, 0.22), (0.28, 0.48),
                         (0.55, -0.30), (-0.18, -0.52)):
                Ellipse(pos=(cx+x*radius-dp(4), cy+y*radius-dp(4)),
                        size=(dp(8), dp(8)))

class StandTerraApp(App):
    def build(self):
        Window.clearcolor = BG
        self.settings_path = Path(self.user_data_dir) / "settings.json"
        self.settings = {"radar": True, "glow": True, "motion": True, "speed": 0.75}
        self.load_settings()
        self.radar_widget = None
        self.root_box = BoxLayout(orientation="vertical",
                                  padding=[dp(14), dp(12), dp(14), dp(8)],
                                  spacing=dp(10))
        self.show_dashboard()
        return self.root_box

    def load_settings(self):
        try:
            if self.settings_path.exists():
                self.settings.update(json.loads(self.settings_path.read_text()))
        except Exception:
            pass

    def save_settings(self):
        try:
            self.settings_path.parent.mkdir(parents=True, exist_ok=True)
            self.settings_path.write_text(json.dumps(self.settings, indent=2))
        except Exception:
            pass

    def header(self):
        row = BoxLayout(size_hint_y=None, height=dp(64), spacing=dp(8))
        names = BoxLayout(orientation="vertical", spacing=dp(1))
        names.add_widget(label("STANDTERRA", 22, TEXT, True))
        names.add_widget(label("SOFTWARE  /  ANDROID", 10, MUTED))
        row.add_widget(names)
        row.add_widget(label("● READY", 11, PURPLE, True, "right"))
        return row

    def nav(self, active):
        row = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(8))
        for title, key in (("DASHBOARD", "home"), ("SETTINGS", "settings")):
            btn = Button(text=title, font_size="11sp", bold=True,
                         color=TEXT if key == active else MUTED,
                         background_normal="",
                         background_color=PURPLE_DARK if key == active else PANEL)
            btn.bind(on_release=lambda inst, k=key: self.show_page(k))
            row.add_widget(btn)
        return row

    def show_page(self, page):
        self.show_settings() if page == "settings" else self.show_dashboard()

    def show_dashboard(self):
        self.root_box.clear_widgets()
        self.root_box.add_widget(self.header())
        self.root_box.add_widget(self.nav("home"))

        scroll = ScrollView(do_scroll_x=False, bar_width=dp(3))
        body = BoxLayout(orientation="vertical", spacing=dp(12),
                         size_hint_y=None)
        body.bind(minimum_height=body.setter("height"))

        if self.settings["radar"]:
            card = Card(orientation="vertical", size_hint_y=None, height=dp(430))
            card.add_widget(label("RADAR PREVIEW", 15, TEXT, True, "center"))
            self.radar_widget = Radar(size_hint=(1, None), height=dp(320))
            self.radar_widget.motion_enabled = self.settings["motion"]
            self.radar_widget.speed = float(self.settings["speed"])
            card.add_widget(self.radar_widget)
            card.add_widget(label("DEMO OBJECTS  •  NOT CONNECTED TO GAME",
                                  9, MUTED, False, "center"))
            body.add_widget(card)
        else:
            self.radar_widget = None
            card = Card(orientation="vertical", size_hint_y=None, height=dp(130))
            card.add_widget(label("RADAR PREVIEW IS OFF", 14, TEXT, True, "center"))
            card.add_widget(label("Enable it in Settings to show the demo radar.",
                                  10, MUTED, False, "center"))
            body.add_widget(card)

        info = Card(orientation="vertical", size_hint_y=None, height=dp(112))
        info.add_widget(label("PROJECT STATUS", 14, TEXT, True))
        info.add_widget(label("Interface is running locally.", 12, MUTED))
        info.add_widget(label("Radar uses decorative sample points only.", 11, MUTED))
        body.add_widget(info)
        scroll.add_widget(body)
        self.root_box.add_widget(scroll)
        self.root_box.add_widget(label("STANDTERRA  •  BUILD 0.3",
                                       9, MUTED, False, "center"))

    def add_setting(self, parent, title, subtitle, key):
        row = BoxLayout(size_hint_y=None, height=dp(54), spacing=dp(8))
        texts = BoxLayout(orientation="vertical", spacing=dp(1))
        texts.add_widget(label(title, 13, TEXT, True))
        texts.add_widget(label(subtitle, 9, MUTED))
        row.add_widget(texts)
        switch = PurpleToggle(state="down" if self.settings[key] else "normal")
        switch.bind(state=lambda inst, state, k=key: self.change_toggle(k, state))
        row.add_widget(switch)
        parent.add_widget(row)

    def show_settings(self):
        self.root_box.clear_widgets()
        self.root_box.add_widget(self.header())
        self.root_box.add_widget(self.nav("settings"))

        scroll = ScrollView(do_scroll_x=False, bar_width=dp(3))
        body = BoxLayout(orientation="vertical", spacing=dp(12),
                         size_hint_y=None)
        body.bind(minimum_height=body.setter("height"))

        card = Card(orientation="vertical", size_hint_y=None, height=dp(250))
        card.add_widget(label("VISUAL SETTINGS", 15, TEXT, True))
        self.add_setting(card, "Radar preview", "Show the demo radar", "radar")
        self.add_setting(card, "Glow effects", "Purple interface accents", "glow")
        self.add_setting(card, "Motion effects", "Animate the radar sweep", "motion")
        body.add_widget(card)

        speed_card = Card(orientation="vertical", size_hint_y=None, height=dp(125))
        speed_card.add_widget(label("RADAR ANIMATION SPEED", 14, TEXT, True))
        slider = Slider(min=0.2, max=2.0, value=float(self.settings["speed"]))
        slider.bind(value=self.change_speed)
        speed_card.add_widget(slider)
        self.speed_label = label(f"Speed: {self.settings['speed']:.1f}x", 11, MUTED)
        speed_card.add_widget(self.speed_label)
        body.add_widget(speed_card)

        save = Button(text="SAVE SETTINGS", size_hint_y=None, height=dp(48),
                      background_normal="", background_color=PURPLE_DARK,
                      color=TEXT, bold=True)
        save.bind(on_release=lambda *_: self.save_settings())
        body.add_widget(save)
        scroll.add_widget(body)
        self.root_box.add_widget(scroll)
        self.root_box.add_widget(label("SETTINGS ARE STORED ON THIS DEVICE",
                                       9, MUTED, False, "center"))

    def change_toggle(self, key, state):
        self.settings[key] = (state == "down")
        if key == "motion" and self.radar_widget:
            self.radar_widget.motion_enabled = self.settings[key]
        self.save_settings()
        if key == "radar":
            self.show_dashboard()

    def change_speed(self, _slider, value):
        self.settings["speed"] = value
        if self.radar_widget:
            self.radar_widget.speed = value
        if hasattr(self, "speed_label"):
            self.speed_label.text = f"Speed: {value:.1f}x"
        self.save_settings()

if __name__ == "__main__":
    StandTerraApp().run()