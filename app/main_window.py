"""پنجره اصلی نرم‌افزار Room Designer."""

import tkinter as tk
from tkinter import filedialog, messagebox

import customtkinter as ctk
from PIL import Image, ImageTk

from core.image_loader import load_image

from core.mask_utils import (
    create_empty_mask,
    create_mask_overlay,
)

from core.mask_editor import apply_brush
import threading

from core.wall_segmenter import WallSegmenter

from tkinter import colorchooser
from core.colorizer import colorize_wall
from core.wallpaper_engine import apply_wallpaper


class RoomDesignerApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Room Designer | طراحی و رنگ‌آمیزی اتاق")
        self.geometry("1100x720")
        self.minsize(850, 560)

        # اطلاعات تصویر
        self.original_image = None
        self.preview_photo = None

        # تنظیمات Zoom و Pan
        self.scale = 1.0
        self.offset_x = 0
        self.offset_y = 0

        self.min_scale = 0.1
        self.max_scale = 8.0

        self.drag_start_x = 0
        self.drag_start_y = 0

        # تنظیمات Grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # تنظیمات ویرایش ماسک
        self.edit_mode = "pan"
        self.brush_radius = 15
        self.brush_active = False
        self.last_brush_position = None

        # موتور تشخیص دیوار
        self.segmenter = WallSegmenter()
        self.is_segmenting = False

        self.current_mask = None
        self.initial_mask = None

        # تنظیمات رنگ‌آمیزی
        self.selected_color = "#3498DB"
        self.color_strength = 0.75
        self.colorized_image = None

        # حالت طراحی دیوار
        self.design_mode = tk.StringVar(value="color")

        # تصویر طرح کاغذدیواری
        self.wallpaper_image = None

        self.wallpaper_result = None

        # ساخت رابط کاربری
        self._create_header()
        self._create_edit_toolbar()
        self._create_color_toolbar()
        self._create_toolbar()
        self._create_preview()

    def _create_header(self):
        """ساخت سربرگ راست‌چین نرم‌افزار."""

        header = ctk.CTkFrame(self, corner_radius=12)
        header.grid(row=0, column=0, padx=18, pady=(18, 10), sticky="ew")

        header.grid_columnconfigure(0, weight=1)

        title = ctk.CTkLabel(
            header,
            text="Room Designer",
            font=ctk.CTkFont(size=24, weight="bold"),
            anchor="e",
        )
        title.grid(row=0, column=0, padx=18, pady=(14, 2), sticky="e")

        subtitle = ctk.CTkLabel(
            header,
            text="شبیه‌سازی رنگ‌آمیزی و کاغذ دیواری اتاق",
            font=ctk.CTkFont(size=13),
            anchor="e",
        )
        subtitle.grid(row=1, column=0, padx=18, pady=(0, 14), sticky="e")

    def _create_toolbar(self):
        """ساخت نوار ابزار راست‌چین."""

        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.grid(row=3, column=0, padx=18, pady=(0, 12), sticky="ew")

        self.load_button = ctk.CTkButton(
            toolbar, text="بارگذاری تصویر اتاق", command=self.open_image
        )
        self.load_button.pack(side="right")

        self.reset_button = ctk.CTkButton(
            toolbar, text="بازنشانی نمایش", command=self.reset_view, state="disabled"
        )
        self.reset_button.pack(side="right", padx=8)

        self.status_label = ctk.CTkLabel(
            toolbar, text="هنوز تصویری بارگذاری نشده است", anchor="w"
        )
        self.status_label.pack(side="left", padx=8)

    def _create_edit_toolbar(self):
        """ساخت نوار ابزار اصلاح دستی ماسک."""

        toolbar = ctk.CTkFrame(self, corner_radius=10)
        toolbar.grid(
            row=2,
            column=0,
            padx=18,
            pady=(0, 8),
            sticky="ew",
        )

        self.segment_button = ctk.CTkButton(
            toolbar,
            text="تشخیص خودکار دیوارها",
            width=150,
            command=self.start_segmentation,
            state="disabled",
        )
        self.segment_button.pack(side="right", padx=5, pady=8)

        self.pan_mode_button = ctk.CTkButton(
            toolbar,
            text="جابه‌جایی تصویر",
            width=120,
            command=lambda: self._set_edit_mode("pan"),
            state="disabled",
        )
        self.pan_mode_button.pack(side="right", padx=5, pady=8)

        self.add_brush_button = ctk.CTkButton(
            toolbar,
            text="افزودن به ماسک",
            width=120,
            command=lambda: self._set_edit_mode("add"),
            state="disabled",
        )
        self.add_brush_button.pack(side="right", padx=5, pady=8)

        self.erase_brush_button = ctk.CTkButton(
            toolbar,
            text="پاک کردن از ماسک",
            width=130,
            command=lambda: self._set_edit_mode("erase"),
            state="disabled",
        )
        self.erase_brush_button.pack(side="right", padx=5, pady=8)

        self.save_mask_button = ctk.CTkButton(
            toolbar,
            text="ذخیره ماسک",
            width=100,
            command=self.save_mask,
            state="disabled",
        )
        self.save_mask_button.pack(side="right", padx=5, pady=8)

        self.reset_mask_button = ctk.CTkButton(
            toolbar,
            text="بازنشانی ماسک",
            width=110,
            command=self.reset_mask,
            state="disabled",
        )
        self.reset_mask_button.pack(side="right", padx=5, pady=8)

        self.brush_size_label = ctk.CTkLabel(
            toolbar,
            text=f"اندازه قلم: {self.brush_radius}",
        )
        self.brush_size_label.pack(side="right", padx=(18, 5))

        self.brush_size_slider = ctk.CTkSlider(
            toolbar,
            from_=1,
            to=100,
            number_of_steps=99,
            width=150,
            command=self._on_brush_size_change,
            state="disabled",
        )
        self.brush_size_slider.set(self.brush_radius)
        self.brush_size_slider.pack(side="right", padx=5, pady=8)

    def _create_color_toolbar(self):
        """ساخت پنل انتخاب حالت طراحی دیوار."""

        toolbar = ctk.CTkFrame(self, corner_radius=10)
        toolbar.grid(
            row=4,
            column=0,
            padx=18,
            pady=(0, 8),
            sticky="ew",
        )

        # انتخاب حالت رنگ
        self.color_mode_radio = ctk.CTkRadioButton(
            toolbar,
            text="رنگ",
            variable=self.design_mode,
            value="color",
            command=self._on_design_mode_change,
        )
        self.color_mode_radio.pack(side="right", padx=10, pady=12)

        # انتخاب حالت کاغذدیواری
        self.wallpaper_mode_radio = ctk.CTkRadioButton(
            toolbar,
            text="کاغذدیواری",
            variable=self.design_mode,
            value="wallpaper",
            command=self._on_design_mode_change,
        )
        self.wallpaper_mode_radio.pack(side="right", padx=10, pady=12)

        # انتخاب رنگ
        self.choose_color_button = ctk.CTkButton(
            toolbar,
            text=self.selected_color,
            width=110,
            fg_color=self.selected_color,
            hover_color=self.selected_color,
            command=self.choose_wall_color,
            state="disabled",
        )
        self.choose_color_button.pack(side="right", padx=8, pady=8)

        # شدت رنگ
        self.strength_label = ctk.CTkLabel(
            toolbar,
            text="شدت رنگ: 75%",
        )
        self.strength_label.pack(side="right", padx=5)

        self.strength_slider = ctk.CTkSlider(
            toolbar,
            from_=0,
            to=100,
            number_of_steps=100,
            width=130,
            command=self._on_strength_change,
            state="disabled",
        )
        self.strength_slider.set(75)
        self.strength_slider.pack(side="right", padx=5, pady=8)

        # دکمه اعمال رنگ
        self.colorize_button = ctk.CTkButton(
            toolbar,
            text="اعمال رنگ",
            command=self.colorize_current_mask,
            state="disabled",
        )
        self.colorize_button.pack(side="right", padx=8, pady=8)

        # بارگذاری طرح کاغذدیواری
        self.load_wallpaper_button = ctk.CTkButton(
            toolbar,
            text="بارگذاری طرح",
            command=self.load_wallpaper,
            state="disabled",
        )
        self.load_wallpaper_button.pack(side="right", padx=8, pady=8)

        self.wallpaper_label = ctk.CTkLabel(
            toolbar,
            text="طرحی انتخاب نشده",
        )
        self.wallpaper_label.pack(side="right", padx=5)

        self.apply_wallpaper_button = ctk.CTkButton(
            toolbar,
            text="اعمال کاغذدیواری",
            command=self.apply_wallpaper_to_wall,
            state="disabled",
        )
        self.apply_wallpaper_button.pack(side="right", padx=8, pady=8)

        # ذخیره تصویر نهایی
        self.save_image_button = ctk.CTkButton(
            toolbar,
            text="ذخیره تصویر نهایی",
            command=self.save_final_image,
            state="disabled",
        )
        self.save_image_button.pack(side="right", padx=8, pady=8)

    def _set_edit_mode(self, mode):
        """تغییر حالت کار با ماوس."""

        if mode not in {"pan", "add", "erase"}:
            return

        self.edit_mode = mode
        self.brush_active = False
        self.last_brush_position = None

        self.preview_canvas.configure(cursor="arrow" if mode == "pan" else "crosshair")

    def _on_brush_size_change(self, value):
        """تغییر شعاع قلم."""

        self.brush_radius = int(float(value))

        self.brush_size_label.configure(text=f"اندازه قلم: {self.brush_radius}")

    def _create_preview(self):
        """ساخت محیط نمایش تصویر."""

        self.preview_frame = ctk.CTkFrame(self, corner_radius=12)

        self.preview_frame.grid(row=1, column=0, padx=18, pady=8, sticky="nsew")

        self.preview_frame.grid_rowconfigure(0, weight=1)
        self.preview_frame.grid_columnconfigure(0, weight=1)

        self.preview_canvas = tk.Canvas(
            self.preview_frame, bg="#E8E8E8", highlightthickness=0, cursor="arrow"
        )

        self.preview_canvas.grid(row=0, column=0, sticky="nsew", padx=2, pady=2)

        self.placeholder_id = self.preview_canvas.create_text(
            0,
            0,
            text="برای شروع، تصویر یک اتاق را بارگذاری کنید",
            font=("Tahoma", 15),
            fill="#555555",
        )

        self.preview_canvas.bind("<Configure>", self._on_canvas_resize)

        # کنترل Zoom با اسکرول موس
        self.preview_canvas.bind("<MouseWheel>", self._on_mouse_wheel)

        # کنترل Pan با کلیک و کشیدن موس
        self.preview_canvas.bind("<ButtonPress-1>", self._on_canvas_press)
        self.preview_canvas.bind("<B1-Motion>", self._on_canvas_drag)
        self.preview_canvas.bind("<ButtonRelease-1>", self._on_canvas_release)

        # پشتیبانی از اسکرول در Linux
        self.preview_canvas.bind("<Button-4>", lambda event: self._zoom(event, 1.1))

        self.preview_canvas.bind("<Button-5>", lambda event: self._zoom(event, 1 / 1.1))

    def open_image(self):
        """انتخاب و بارگذاری تصویر اتاق."""

        file_path = filedialog.askopenfilename(
            title="انتخاب تصویر اتاق",
            filetypes=[
                ("Image files", "*.jpg *.jpeg *.png"),
                ("JPEG", "*.jpg *.jpeg"),
                ("PNG", "*.png"),
            ],
        )

        if not file_path:
            return

        try:
            image = load_image(file_path)

            self.original_image = image

            self.current_mask = None
            self.initial_mask = None
            self.colorized_image = None
            self._update_design_controls()

            self.preview_canvas.delete(self.placeholder_id)

            self.preview_canvas.update_idletasks()

            self.reset_button.configure(state="normal")

            self.pan_mode_button.configure(state="normal")
            self.add_brush_button.configure(state="normal")
            self.erase_brush_button.configure(state="normal")
            self.brush_size_slider.configure(state="normal")

            self._set_edit_mode("pan")

            self._fit_image()

            self._update_status()

            self.segment_button.configure(state="normal")

        except Exception as exc:
            messagebox.showerror("خطا در بارگذاری تصویر", str(exc))

    def _fit_image(self):
        """قرار دادن کل تصویر در محدوده نمایش."""

        if self.original_image is None:
            return

        canvas_width = self.preview_canvas.winfo_width()
        canvas_height = self.preview_canvas.winfo_height()

        image_width, image_height = self.original_image.size

        available_width = max(1, canvas_width - 40)
        available_height = max(1, canvas_height - 40)

        scale_x = available_width / image_width
        scale_y = available_height / image_height

        self.scale = min(scale_x, scale_y)

        self.offset_x = (canvas_width - image_width * self.scale) / 2

        self.offset_y = (canvas_height - image_height * self.scale) / 2

        self._render_image()

    def _render_image(self):
        """رندر تصویر بر اساس میزان Zoom و موقعیت فعلی."""

        if self.original_image is None:
            return

        image_width, image_height = self.original_image.size

        new_width = max(1, int(image_width * self.scale))

        new_height = max(1, int(image_height * self.scale))

        display_image = self._get_display_image()

        resized_image = display_image.resize(
            (new_width, new_height), Image.Resampling.LANCZOS
        )

        self.preview_photo = ImageTk.PhotoImage(resized_image)

        self.preview_canvas.delete("image")

        self.preview_canvas.create_image(
            self.offset_x,
            self.offset_y,
            image=self.preview_photo,
            anchor="nw",
            tags="image",
        )

        self.preview_canvas.tag_lower("image")

        self._update_status()

    def _on_mouse_wheel(self, event):
        """مدیریت اسکرول موس."""

        if self.original_image is None:
            return

        if event.delta > 0:
            factor = 1.1
        else:
            factor = 1 / 1.1

        self._zoom(event, factor)

    def _zoom(self, event, factor):
        """بزرگ‌نمایی یا کوچک‌نمایی حول موقعیت نشانگر موس."""

        if self.original_image is None:
            return

        new_scale = self.scale * factor

        new_scale = max(self.min_scale, min(new_scale, self.max_scale))

        if new_scale == self.scale:
            return

        # مختصات نقطه زیر نشانگر در تصویر اصلی
        image_x = (event.x - self.offset_x) / self.scale

        image_y = (event.y - self.offset_y) / self.scale

        self.scale = new_scale

        # ثابت نگه داشتن نقطه زیر نشانگر هنگام Zoom
        self.offset_x = event.x - image_x * self.scale

        self.offset_y = event.y - image_y * self.scale

        self._render_image()

    def _start_pan(self, event):
        """ثبت موقعیت اولیه موس برای جابه‌جایی."""

        if self.original_image is None:
            return

        self.drag_start_x = event.x
        self.drag_start_y = event.y

    def _pan_image(self, event):
        """جابه‌جایی تصویر با کشیدن موس."""

        if self.original_image is None:
            return

        dx = event.x - self.drag_start_x
        dy = event.y - self.drag_start_y

        self.offset_x += dx
        self.offset_y += dy

        self.drag_start_x = event.x
        self.drag_start_y = event.y

        self._render_image()

    def reset_view(self):
        """بازگرداندن تصویر به حالت اولیه."""

        if self.original_image is None:
            return

        self._fit_image()

    def _on_canvas_resize(self, event):
        """مدیریت تغییر اندازه محیط نمایش."""

        if self.original_image is None:
            self.preview_canvas.coords(
                self.placeholder_id, event.width / 2, event.height / 2
            )

    def _update_status(self):
        """به‌روزرسانی اطلاعات تصویر و میزان Zoom."""

        if self.original_image is None:
            return

        width, height = self.original_image.size

        zoom_percent = int(self.scale * 100)

        self.status_label.configure(
            text=f"{width} × {height} پیکسل | Zoom: {zoom_percent}%"
        )

    def toggle_test_mask(self):
        """نمایش یا مخفی کردن ماسک آزمایشی."""

        if self.original_image is None:
            return

        if self.current_mask is None:
            width, height = self.original_image.size

            self.current_mask = create_empty_mask(self.original_image)

            # انتخاب یک محدوده فرضی در مرکز تصویر
            self.current_mask[
                int(height * 0.2) : int(height * 0.8),
                int(width * 0.15) : int(width * 0.85),
            ] = 255

        else:
            self.current_mask = None

        self._render_image()

    def _get_display_image(self):
        """انتخاب تصویر مناسب برای نمایش."""

        if self.wallpaper_result is not None:
            return self.wallpaper_result

        if self.colorized_image is not None:
            return self.colorized_image

        if self.current_mask is None:
            return self.original_image

        return create_mask_overlay(
            self.original_image,
            self.current_mask,
        )

    def _on_canvas_press(self, event):
        """شروع عملیات متناسب با ابزار انتخاب‌شده."""

        if self.original_image is None:
            return

        if self.edit_mode == "pan":
            self._start_pan(event)

        else:
            self.brush_active = True
            self.last_brush_position = None
            self._paint_at_event(event)

    def _on_canvas_drag(self, event):
        """اجرای قلم یا جابه‌جایی تصویر هنگام کشیدن ماوس."""

        if self.original_image is None:
            return

        if self.edit_mode == "pan":
            self._pan_image(event)

        elif self.brush_active:
            self._paint_at_event(event)

    def _on_canvas_release(self, event):
        """پایان عملیات قلم."""

        self.brush_active = False
        self.last_brush_position = None

    def _paint_at_event(self, event):
        """اعمال قلم روی ماسک با درنظرگرفتن Zoom و Pan."""

        if self.original_image is None:
            return

        # تبدیل مختصات Canvas به مختصات تصویر اصلی
        image_x = int((event.x - self.offset_x) / self.scale)
        image_y = int((event.y - self.offset_y) / self.scale)

        width, height = self.original_image.size

        # جلوگیری از نقاشی خارج از تصویر
        if not (0 <= image_x < width and 0 <= image_y < height):
            return

        # ساخت ماسک خالی در صورت نیاز
        if self.current_mask is None:
            self.current_mask = create_empty_mask(self.original_image)

        # تعیین حالت عملیات قلم
        mode = self.edit_mode

        # اتصال نقاط متوالی برای جلوگیری از ایجاد فاصله در مسیر قلم
        if self.last_brush_position is not None:
            last_x, last_y = self.last_brush_position

            import math

            distance = math.hypot(
                image_x - last_x,
                image_y - last_y,
            )

            steps = max(1, int(distance / max(1, self.brush_radius / 2)))

            for step in range(1, steps + 1):
                x = int(last_x + (image_x - last_x) * step / steps)
                y = int(last_y + (image_y - last_y) * step / steps)

                self.current_mask = apply_brush(
                    self.current_mask,
                    x=x,
                    y=y,
                    radius=self.brush_radius,
                    mode=mode,
                )

        else:
            self.current_mask = apply_brush(
                self.current_mask,
                x=image_x,
                y=image_y,
                radius=self.brush_radius,
                mode=mode,
            )

        self.last_brush_position = (image_x, image_y)
        self.save_mask_button.configure(state="normal")
        self._update_design_controls()

        self.colorized_image = None

        # نمایش نتیجه جدید
        self._render_image()

    def start_segmentation(self):
        """شروع تشخیص دیوارها در پس‌زمینه."""

        if self.original_image is None or self.is_segmenting:
            return

        self.is_segmenting = True
        self.segment_button.configure(
            text="در حال تشخیص...",
            state="disabled",
        )
        self.load_button.configure(state="disabled")

        self.status_label.configure(text="در حال پردازش تصویر...")

        self.segmentation_result = None
        self.segmentation_error = None

        self.segmentation_thread = threading.Thread(
            target=self._run_segmentation,
            daemon=True,
        )
        self.segmentation_thread.start()

        self.after(100, self._check_segmentation)

    def _run_segmentation(self):
        """اجرای مدل خارج از Thread رابط کاربری."""

        try:
            result = self.segmenter.segment(self.original_image)
            self.segmentation_result = result

        except Exception as exc:
            self.segmentation_error = str(exc)

    def _check_segmentation(self):
        """بررسی پایان پردازش و نمایش نتیجه."""

        if self.segmentation_thread.is_alive():
            self.after(100, self._check_segmentation)
            return

        self.is_segmenting = False

        self.segment_button.configure(
            text="تشخیص خودکار دیوارها",
            state="normal",
        )
        self.load_button.configure(state="normal")

        if self.segmentation_error is not None:
            messagebox.showerror(
                "خطا در تشخیص دیوارها",
                self.segmentation_error,
            )
            self.status_label.configure(text="تشخیص دیوارها ناموفق بود.")
            return

        if self.segmentation_result is not None:
            # نگهداری نسخه اصلی خروجی هوش مصنوعی
            self.initial_mask = self.segmentation_result.copy()

            # ماسک فعلی برای ویرایش دستی
            self.current_mask = self.initial_mask.copy()

            self.colorized_image = None

            self._update_design_controls()

            self.save_mask_button.configure(state="normal")
            self.reset_mask_button.configure(state="normal")

            self._render_image()

            self.status_label.configure(text="تشخیص دیوارها با موفقیت انجام شد.")

    def save_mask(self):
        """ذخیره ماسک فعلی به‌صورت تصویر PNG."""

        if self.current_mask is None:
            messagebox.showwarning(
                "ماسکی وجود ندارد",
                "ابتدا دیوارها را تشخیص دهید یا ماسک را با قلم ایجاد کنید.",
            )
            return

        file_path = filedialog.asksaveasfilename(
            title="ذخیره ماسک دیوار",
            defaultextension=".png",
            filetypes=[("PNG Image", "*.png")],
            initialfile="wall_mask.png",
        )

        if not file_path:
            return

        try:
            Image.fromarray(self.current_mask).save(file_path)

            messagebox.showinfo(
                "ذخیره موفق",
                "ماسک با موفقیت ذخیره شد.",
            )

        except Exception as exc:
            messagebox.showerror(
                "خطا در ذخیره ماسک",
                str(exc),
            )

    def reset_mask(self):
        """بازگرداندن ماسک به نتیجه اولیه SegFormer."""

        if self.initial_mask is None:
            return

        self.current_mask = self.initial_mask.copy()

        self._render_image()

        messagebox.showinfo(
            "بازنشانی ماسک",
            "ماسک به نتیجه اولیه تشخیص هوشمند بازگشت.",
        )

    def choose_wall_color(self):
        """باز کردن پنجره انتخاب رنگ."""

        result = colorchooser.askcolor(
            color=self.selected_color,
            title="انتخاب رنگ دیوار",
        )

        if result[1] is None:
            return

        self.selected_color = result[1]

        self.choose_color_button.configure(
            text=self.selected_color,
            fg_color=self.selected_color,
            hover_color=self.selected_color,
        )

    def _on_strength_change(self, value):
        """تغییر شدت رنگ‌آمیزی."""

        self.color_strength = float(value) / 100

        percentage = int(float(value))

        self.strength_label.configure(text=f"شدت رنگ: {percentage}%")

    def colorize_current_mask(self):
        """رنگ‌آمیزی دیوار بر اساس ماسک فعلی."""

        if self.original_image is None or self.current_mask is None:
            messagebox.showwarning(
                "ماسک موجود نیست",
                "ابتدا دیوارها را تشخیص دهید یا با قلم انتخاب کنید.",
            )
            return

        try:
            self.wallpaper_result = None
            self.colorized_image = colorize_wall(
                image=self.original_image,
                mask=self.current_mask,
                color=self.selected_color,
                strength=self.color_strength,
            )

            self.save_image_button.configure(state="normal")
            
            self.save_image_button.configure(state="normal")

            self._render_image()

            self.status_label.configure(text="رنگ‌آمیزی دیوار با موفقیت انجام شد.")

        except Exception as exc:
            messagebox.showerror(
                "خطا در رنگ‌آمیزی",
                str(exc),
            )

    def save_final_image(self):
        """ذخیره تصویر نهایی رنگ‌آمیزی یا کاغذدیواری."""

        if self.wallpaper_result is not None:
            final_image = self.wallpaper_result

        elif self.colorized_image is not None:
            final_image = self.colorized_image

        else:
            messagebox.showwarning(
                "تصویری وجود ندارد",
                "ابتدا رنگ‌آمیزی یا اعمال کاغذدیواری را انجام دهید.",
            )
            return

        file_path = filedialog.asksaveasfilename(
            title="ذخیره تصویر نهایی",
            defaultextension=".png",
            filetypes=[
                ("PNG Image", "*.png"),
                ("JPEG Image", "*.jpg"),
            ],
            initialfile="room_design.png",
        )

        if not file_path:
            return

        try:
            final_image.save(file_path)

            messagebox.showinfo("ذخیره موفق", "تصویر نهایی با موفقیت ذخیره شد.")

        except Exception as exc:
            messagebox.showerror("خطا در ذخیره تصویر", str(exc))

    def _on_design_mode_change(self):
        """فعال و غیرفعال کردن ابزارها بر اساس حالت طراحی."""

        self.colorized_image = None

        self._update_design_controls()

        if self.original_image is not None:
            self._render_image()

    def _update_design_controls(self):
        """تنظیم وضعیت دکمه‌های طراحی دیوار."""

        is_color_mode = self.design_mode.get() == "color"
        has_mask = self.current_mask is not None

        # انتخاب رنگ همیشه در حالت رنگ فعال است
        self.choose_color_button.configure(
            state="normal" if is_color_mode else "disabled"
        )

        # تنظیم شدت رنگ
        self.strength_slider.configure(state="normal" if is_color_mode else "disabled")

        # اعمال رنگ فقط با وجود ماسک
        self.colorize_button.configure(
            state="normal" if is_color_mode and has_mask else "disabled"
        )

        # بارگذاری طرح فقط در حالت کاغذدیواری
        self.load_wallpaper_button.configure(
            state="normal" if not is_color_mode else "disabled"
        )

        self.apply_wallpaper_button.configure(
            state=(
                "normal"
                if not is_color_mode and has_mask and self.wallpaper_image is not None
                else "disabled"
            )
        )

    def load_wallpaper(self):
        """بارگذاری تصویر طرح کاغذدیواری."""

        file_path = filedialog.askopenfilename(
            title="انتخاب طرح کاغذدیواری",
            filetypes=[
                ("Image files", "*.jpg *.jpeg *.png"),
            ],
        )

        if not file_path:
            return

        try:
            self.wallpaper_image = load_image(file_path)

            self.wallpaper_label.configure(text="طرح بارگذاری شد")

            self.status_label.configure(text="طرح کاغذدیواری با موفقیت بارگذاری شد.")

        except Exception as exc:
            messagebox.showerror(
                "خطا در بارگذاری طرح",
                str(exc),
            )

    def apply_wallpaper_to_wall(self):
        """اعمال طرح کاغذدیواری روی دیوار."""

        if self.original_image is None or self.current_mask is None:
            messagebox.showwarning(
                "ماسک موجود نیست",
                "ابتدا دیوارها را تشخیص دهید یا ماسک را دستی ایجاد کنید.",
            )
            return

        if self.wallpaper_image is None:
            messagebox.showwarning(
                "طرح موجود نیست",
                "ابتدا یک طرح کاغذدیواری بارگذاری کنید.",
            )
            return

        try:
            self.colorized_image = None
            self.wallpaper_result = apply_wallpaper(
                image=self.original_image,
                mask=self.current_mask,
                wallpaper=self.wallpaper_image,
                strength=1.0,
                tile_scale=0.35,
            )
            self.save_image_button.configure(state="normal")
            self._render_image()

            self.status_label.configure(text="کاغذدیواری با موفقیت روی دیوار اعمال شد.")

        except Exception as exc:
            messagebox.showerror(
                "خطا در اعمال کاغذدیواری",
                str(exc),
            )
