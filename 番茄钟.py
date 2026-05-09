import tkinter as tk
from tkinter import font
import json
import os
import ctypes
from datetime import datetime

DATA_FILE = os.path.join(os.path.dirname(__file__), "pomodoro_data.json")

TOMATO = "#ff6b6b"
TOMATO_DARK = "#ee5a5a"
TOMATO_LIGHT = "#ff9999"
STEM = "#4ecdc4"
LEAF = "#45b7b8"
WHITE = "#ffffff"
CREAM = "#fff5f5"
BLACK = "#444444"
PINK = "#ffb3b3"
BTN_GRAY = "#d9d9d9"
TRANSP = "#ff00ff"

SIZE = 460
CX = SIZE // 2


def qfont(size, bold=False):
    return ("Microsoft JhengHei UI", size, "bold" if bold else "normal")


class TomatoApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("番茄钟")
        self.root.overrideredirect(True)
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"{SIZE}x{SIZE}+{sw//2-SIZE//2}+{sh//2-SIZE//2}")
        self.root.configure(bg=TRANSP)
        self.root.wm_attributes("-transparentcolor", TRANSP)
        self.root.wm_attributes("-topmost", True)
        self._set_circle()

        self.mode = "focus"
        self.running = False
        self.paused = False
        self.timer_id = None
        self.time_left = 25 * 60
        self.total_time = 25 * 60
        self.drag_data = {}
        self.focus_mins = 25
        self.short_mins = 5
        self.long_mins = 15
        self.load_data()
        self.build()
        self.update_display()

    def _set_circle(self):
        try:
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            hrgn = ctypes.windll.gdi32.CreateRoundRectRgn(0, 0, SIZE, SIZE, SIZE, SIZE)
            ctypes.windll.user32.SetWindowRgn(hwnd, hrgn, True)
        except:
            pass

    def build(self):
        c = tk.Canvas(self.root, width=SIZE, height=SIZE, bg=TRANSP, highlightthickness=0)
        c.pack()
        self.c = c

        # tomato body
        c.create_oval(12, 12, SIZE - 12, SIZE - 12, fill=TOMATO, outline=TOMATO_DARK, width=3)

        # stem + leaf
        c.create_arc(205, -8, 255, 40, start=180, extent=180, fill=STEM, outline=LEAF, width=2)
        c.create_oval(215, 2, 240, 24, fill=LEAF, outline=STEM, width=1)

        # eyes
        for ex, ep in [(155, 170), (275, 290)]:
            c.create_oval(ex, 120, ex + 55, 175, fill=WHITE, outline=TOMATO_DARK, width=2)
            c.create_oval(ep, 138, ep + 25, 163, fill=BLACK)
            c.create_oval(ep + 5, 142, ep + 16, 153, fill=WHITE)

        # blush
        c.create_oval(120, 190, 158, 228, fill=PINK, outline="")
        c.create_oval(302, 190, 340, 228, fill=PINK, outline="")

        # timer
        self.timer_id = c.create_text(CX, 255, text="25:00", font=qfont(52, True), fill=WHITE)

        # mouth
        c.create_arc(207, 280, 253, 312, start=0, extent=180, fill="", outline=WHITE, width=3, style="arc")

        # mode pills
        self.mode_ids = {}
        for key, lbl, x in [("focus", "专注", CX - 90), ("short", "短休", CX), ("long", "长休", CX + 90)]:
            b = c.create_oval(x - 40, 318, x + 40, 348, fill=WHITE, outline=TOMATO_LIGHT, width=2, state="hidden")
            t = c.create_text(x, 333, text=lbl, font=qfont(12), fill=TOMATO, anchor="center")
            c.tag_bind(t, "<Button-1>", lambda e, k=key: self.switch_mode(k))
            self.mode_ids[key] = (b, t)
        self._refresh_modes()

        # status
        self.status_id = c.create_text(CX, 373, text="🍅 准备开始", font=qfont(12), fill=CREAM)

        # stats
        self.stat_id = c.create_text(CX, 396, text=f"今日 {self.today_count}  |  累计 {self.total_count}",
                                     font=qfont(10), fill=CREAM)

        # buttons
        self._btn(120, 420, 90, 34, "▶ 开始", self.toggle, STEM, "#3dbdb5")
        self._btn(CX, 420, 90, 34, "↻ 重置", self.reset, "#f8b4b4", "#f09a9a")
        self._btn(SIZE - 120, 420, 90, 34, "⚙ 设置", self.toggle_settings, BTN_GRAY, "#c0c0c0")

        # close hint
        c.create_text(CX, SIZE - 12, text="右键关闭", font=qfont(9), fill=CREAM)

        # drag
        d = c.create_rectangle(30, 30, SIZE - 30, SIZE - 60, fill="", outline="", tags="d")
        c.tag_bind("d", "<ButtonPress-1>", self.drag_start)
        c.tag_bind("d", "<B1-Motion>", self.drag_move)
        c.bind("<Button-3>", lambda e: self.root.destroy())

        self.settings_frame = None

    def _btn(self, x, y, w, h, text, cmd, color, hov):
        c = self.c
        r = h // 2
        for ox in [-1, 1]:
            c.create_oval(x + ox * (w // 2 - r), y - r, x + ox * (w // 2 - r) + h, y + r,
                          fill=color, outline=WHITE, width=2)
        c.create_rectangle(x - w // 2, y - r, x + w // 2, y + r, fill=color, outline=WHITE, width=2)
        t = c.create_text(x, y, text=text, font=qfont(12, True), fill=WHITE)
        tag = f"b_{text}"
        area = c.create_rectangle(x - w // 2, y - r, x + w // 2, y + r, fill="", outline="", tags=tag)
        c.tag_bind(tag, "<Button-1>", lambda e, fn=cmd: fn())

    def _refresh_modes(self):
        for key, (b, t) in self.mode_ids.items():
            active = key == self.mode
            self.c.itemconfig(b, state="normal" if active else "hidden")
            self.c.itemconfig(t, font=qfont(12, bold=active))

    def switch_mode(self, key):
        if self.running and not self.paused:
            return
        map = {"focus": "focus", "short": "short_break", "long": "long_break"}
        m = map.get(key)
        if not m or self.mode == m:
            return
        self.mode = m
        self._refresh_modes()
        if not self.running:
            mins = self.get_time()
            self.time_left = mins * 60
            self.total_time = self.time_left
            self.update_display()
            labels = {"focus": "🍅 准备开始", "short_break": "☕ 准备休息", "long_break": "🌿 准备长休"}
            self.c.itemconfig(self.status_id, text=labels[self.mode])

    def get_time(self):
        return {"focus": self.focus_mins, "short_break": self.short_mins, "long_break": self.long_mins}[self.mode]

    def toggle(self):
        if not self.running:
            self.running = True
            self.paused = False
            labels = {"focus": "🍅 专注中 ~", "short_break": "☕ 休息下 ~", "long_break": "🌿 休息中 ~"}
            self.c.itemconfig(self.status_id, text=labels[self.mode])
            self.tick()
        else:
            if self.timer_id:
                self.root.after_cancel(self.timer_id)
                self.timer_id = None
            self.running = False
            self.paused = True
            self.c.itemconfig(self.status_id, text="⏸ 暂停了 ~")

    def tick(self):
        if not self.running:
            return
        self.time_left -= 1
        self.update_display()
        if self.time_left <= 0:
            self.running = False
            self.paused = False
            if self.mode == "focus":
                self.today_count += 1
                self.total_count += 1
                self.save_data()
                self.c.itemconfig(self.stat_id, text=f"今日 {self.today_count}  |  累计 {self.total_count}")
                self.c.itemconfig(self.status_id, text="🎉 太棒啦！休息一下")
            else:
                self.c.itemconfig(self.status_id, text="💪 休息结束，加油~")
            self._flash()
            self.beep()
            return
        self.timer_id = self.root.after(1000, self.tick)

    def _flash(self):
        self.root.attributes("-topmost", True)
        self.root.focus_force()
        self.root.after(2000, lambda: self.root.attributes("-topmost", False))

    def beep(self):
        try:
            import winsound
            for f, d in [(523, 150), (659, 150), (784, 200)]:
                winsound.Beep(f, d)
        except:
            pass

    def reset(self):
        if self.timer_id:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None
        self.running = False
        self.paused = False
        mins = self.get_time()
        self.time_left = mins * 60
        self.total_time = self.time_left
        self.update_display()
        self.c.itemconfig(self.status_id, text="🔄 重置了 ~")

    def update_display(self):
        m = self.time_left // 60
        s = self.time_left % 60
        self.c.itemconfig(self.timer_id, text=f"{m:02d}:{s:02d}")

    def drag_start(self, e):
        self.drag_data = {"x": e.x, "y": e.y}

    def drag_move(self, e):
        dx = e.x - self.drag_data["x"]
        dy = e.y - self.drag_data["y"]
        self.root.geometry(f"+{self.root.winfo_x()+dx}+{self.root.winfo_y()+dy}")

    def toggle_settings(self):
        if self.settings_frame:
            self.hide_settings()
        else:
            self.show_settings()

    def show_settings(self):
        sf = tk.Frame(self.root, bg=TOMATO, highlightbackground=WHITE, highlightthickness=2)
        sf.place(x=50, y=340, width=SIZE - 100, height=105)
        self.settings_frame = sf
        entries = {}
        for i, (label, key, val) in enumerate([
            ("专注", "f", self.focus_mins),
            ("短休", "s", self.short_mins),
            ("长休", "l", self.long_mins)
        ]):
            row = tk.Frame(sf, bg=TOMATO)
            row.pack(fill="x", pady=2, padx=10)
            tk.Label(row, text=f"{label} ", bg=TOMATO, fg=WHITE, font=qfont(12)).pack(side="left")
            e = tk.Entry(row, width=5, justify="center", font=qfont(12, True),
                         bg=WHITE, fg=TOMATO, relief="flat", bd=4)
            e.insert(0, str(val))
            e.pack(side="right")
            tk.Label(row, text="分钟", bg=TOMATO, fg=CREAM, font=qfont(10)).pack(side="right")
            entries[key] = e
        br = tk.Frame(sf, bg=TOMATO)
        br.pack(pady=3)
        tk.Button(br, text="✓ 确定", command=lambda: self.apply_set(entries),
                  bg=STEM, fg=WHITE, font=qfont(11, True), relief="flat", bd=0,
                  padx=18).pack(side="left", padx=4)
        tk.Button(br, text="✕ 取消", command=self.hide_settings,
                  bg="#f8b4b4", fg=WHITE, font=qfont(10), relief="flat", bd=0,
                  padx=14).pack(side="left", padx=4)

    def hide_settings(self):
        if self.settings_frame:
            self.settings_frame.destroy()
            self.settings_frame = None

    def apply_set(self, entries):
        try:
            self.focus_mins = max(1, int(entries["f"].get()))
            self.short_mins = max(1, int(entries["s"].get()))
            self.long_mins = max(1, int(entries["l"].get()))
            if not self.running:
                self.time_left = self.get_time() * 60
                self.total_time = self.time_left
                self.update_display()
            self.hide_settings()
            self.c.itemconfig(self.status_id, text="✅ 已保存 ~")
        except:
            self.c.itemconfig(self.status_id, text="❌ 输入数字 ~")

    def load_data(self):
        self.today_count = 0
        self.total_count = 0
        try:
            if os.path.exists(DATA_FILE):
                with open(DATA_FILE) as f:
                    d = json.load(f)
                today = datetime.now().strftime("%Y-%m-%d")
                self.total_count = d.get("total", 0)
                self.today_count = d.get("days", {}).get(today, 0)
        except:
            pass

    def save_data(self):
        try:
            d = {}
            if os.path.exists(DATA_FILE):
                with open(DATA_FILE) as f:
                    d = json.load(f)
            today = datetime.now().strftime("%Y-%m-%d")
            d["total"] = self.total_count
            d.setdefault("days", {})[today] = self.today_count
            with open(DATA_FILE, "w") as f:
                json.dump(d, f)
        except:
            pass

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    TomatoApp().run()
