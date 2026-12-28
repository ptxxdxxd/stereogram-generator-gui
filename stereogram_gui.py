import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

from PIL import Image, ImageTk

from stereogram import DepthMap, load_depth_map, load_texture, render_stereogram

IMAGE_TYPES = [("Image files", "*.png *.jpg *.jpeg *.bmp")]
PREVIEW_SIZE = (550, 550)


class StereogramApp:
    def __init__(self, root: tk.Tk) -> None:
        self.depth_map: DepthMap | None = None
        self.texture: Image.Image | None = None
        self.stereogram: Image.Image | None = None
        self.preview_image: ImageTk.PhotoImage | None = None

        root.title("Stereogram Generator")
        controls = tk.Frame(root)
        controls.pack(padx=14, pady=10, expand=True, fill="both")
        controls.columnconfigure(1, weight=1)

        tk.Label(controls, text="Depth map (black shape on white):").grid(
            row=0, column=0, sticky="w"
        )
        tk.Button(controls, text="Open depth map", command=self.open_depth_map).grid(
            row=0, column=1, sticky="ew"
        )
        tk.Label(controls, text="Texture (any image):").grid(row=1, column=0, sticky="w")
        tk.Button(controls, text="Open texture", command=self.open_texture).grid(
            row=1, column=1, sticky="ew"
        )

        self.pattern_width = tk.IntVar(value=80)
        tk.Label(controls, text="Pattern width (px)").grid(row=2, column=0, sticky="w")
        tk.Scale(
            controls,
            from_=30,
            to=200,
            orient=tk.HORIZONTAL,
            variable=self.pattern_width,
            command=lambda _: self.refresh_preview(),
        ).grid(row=2, column=1, sticky="ew")

        self.depth_strength = tk.IntVar(value=20)
        tk.Label(controls, text="Depth strength (px)").grid(row=3, column=0, sticky="w")
        tk.Scale(
            controls,
            from_=6,
            to=40,
            orient=tk.HORIZONTAL,
            variable=self.depth_strength,
            command=lambda _: self.refresh_preview(),
        ).grid(row=3, column=1, sticky="ew")

        tk.Button(controls, text="Save stereogram", command=self.save).grid(
            row=4, column=1, sticky="ew"
        )

        self.preview = tk.Label(root, bg="black")
        self.preview.pack(pady=15)
        self.status = tk.Label(root, text="Open a depth map and a texture.", anchor="w")
        self.status.pack(fill="x", padx=14)
        tk.Label(
            root,
            text="To see the shape, look through the image as if at a wall behind it.",
            anchor="w",
        ).pack(fill="x", padx=14, pady=(0, 10))

    def open_depth_map(self) -> None:
        path = filedialog.askopenfilename(title="Open depth map", filetypes=IMAGE_TYPES)
        if not path:
            return
        try:
            self.depth_map = load_depth_map(Path(path))
        except (OSError, Image.DecompressionBombError) as err:
            report_unreadable(path, err)
            return
        self.refresh_preview()

    def open_texture(self) -> None:
        path = filedialog.askopenfilename(title="Open texture", filetypes=IMAGE_TYPES)
        if not path:
            return
        try:
            self.texture = load_texture(Path(path))
        except (OSError, Image.DecompressionBombError) as err:
            report_unreadable(path, err)
            return
        self.refresh_preview()

    def refresh_preview(self) -> None:
        if self.depth_map is None or self.texture is None:
            return
        self.stereogram = render_stereogram(
            self.depth_map, self.texture, self.pattern_width.get(), self.depth_strength.get()
        )
        thumbnail = self.stereogram.copy()
        thumbnail.thumbnail(PREVIEW_SIZE)
        self.preview_image = ImageTk.PhotoImage(thumbnail)
        self.preview.config(image=self.preview_image)
        h, w = self.depth_map.shape
        self.status.config(text=f"{w}x{h} stereogram")

    def save(self) -> None:
        if self.stereogram is None:
            messagebox.showinfo("Nothing to save", "Open a depth map and a texture first.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".png", filetypes=[("PNG image", "*.png")]
        )
        if path:
            self.stereogram.save(path)
            self.status.config(text=f"Saved {Path(path).name}")


def report_unreadable(path: str, err: Exception) -> None:
    # UnidentifiedImageError (not an image) and FileNotFoundError are both OSErrors.
    messagebox.showerror("Could not open image", f"{path}\n\n{err}")


def main() -> None:
    root = tk.Tk()
    StereogramApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
