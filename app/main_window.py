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

        self._create_header()
        self._create_toolbar()
        self._create_preview()

        self.current_mask = None

    def _create_header(self):
        """ساخت سربرگ نرم‌افزار."""

        header = ctk.CTkFrame(self, corner_radius=12)
        header.grid(row=0, column=0, padx=18, pady=(18, 10), sticky="ew")

        header.grid_columnconfigure(0, weight=1)

        title = ctk.CTkLabel(
            header,
            text="Room Designer",
            font=ctk.CTkFont(size=24, weight="bold"),
        )
        title.grid(row=0, column=0, padx=18, pady=(14, 2), sticky="w")

        subtitle = ctk.CTkLabel(
            header,
            text="شبیه‌سازی رنگ‌آمیزی و کاغذ دیواری اتاق",
            font=ctk.CTkFont(size=13),
        )
        subtitle.grid(row=1, column=0, padx=18, pady=(0, 14), sticky="w")

    def _create_toolbar(self):
        """ساخت نوار ابزار."""

        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.grid(row=2, column=0, padx=18, pady=(0, 12), sticky="ew")

        self.load_button = ctk.CTkButton(
            toolbar, text="بارگذاری تصویر اتاق", command=self.open_image
        )
        self.load_button.pack(side="left")

        self.reset_button = ctk.CTkButton(
            toolbar, text="بازنشانی نمایش", command=self.reset_view, state="disabled"
        )
        self.reset_button.pack(side="left", padx=8)

        self.mask_button = ctk.CTkButton(
            toolbar,
            text="نمایش ماسک آزمایشی",
            command=self.toggle_test_mask,
            state="disabled",
        )
        self.mask_button.pack(side="left", padx=8)

        self.status_label = ctk.CTkLabel(toolbar, text="هنوز تصویری بارگذاری نشده است")
        self.status_label.pack(side="right", padx=8)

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
        self.preview_canvas.bind("<ButtonPress-1>", self._start_pan)

        self.preview_canvas.bind("<B1-Motion>", self._pan_image)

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

            self.preview_canvas.delete(self.placeholder_id)

            self.preview_canvas.update_idletasks()

            self.reset_button.configure(state="normal")

            self.mask_button.configure(state="normal")

            self._fit_image()

            self._update_status()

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

            self.mask_button.configure(text="مخفی کردن ماسک")

        else:
            self.current_mask = None

            self.mask_button.configure(text="نمایش ماسک آزمایشی")

        self._render_image()

    def _get_display_image(self):
        """انتخاب تصویر اصلی یا تصویر دارای ماسک."""

        if self.current_mask is None:
            return self.original_image

        return create_mask_overlay(self.original_image, self.current_mask)
