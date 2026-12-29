"""نقطه ورود نرم‌افزار Room Designer."""

import customtkinter as ctk
from app.main_window import RoomDesignerApp


def main():
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")
    app = RoomDesignerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
