from __future__ import annotations

from datetime import datetime
import tkinter as tk
from pathlib import Path
import re
import webbrowser
from tkinter import filedialog, messagebox, ttk

from .video import export_text_video

DEFAULT_TEXT = """This app lets you type any text into a desktop window and turn that text into a video.

When you export, the app makes an MP4 with a black background and white text. It also reads the text out loud, so the finished video includes spoken audio as well as the words on screen.

The app was made in Python with Tkinter for the desktop interface. The video frames are drawn with Pillow, the MP4 is written with imageio and ffmpeg, and the voice track is generated with the built-in Windows text to speech engine through PowerShell.

It also creates a filename automatically using the first five words of the text and a timestamp, and it opens the video as soon as the export is finished."""


class DesktopApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Python Desktop App")
        self.geometry("920x600")
        self.minsize(760, 480)
        self.configure(bg="#f4efe7")

        self._status = tk.StringVar(value="Ready")

        self._configure_theme()
        self._build_layout()

    def _configure_theme(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")

        style.configure("Root.TFrame", background="#f4efe7")
        style.configure("Sidebar.TFrame", background="#1f2a44")
        style.configure("Panel.TFrame", background="#fffdf8")

        style.configure(
            "Title.TLabel",
            background="#fffdf8",
            foreground="#1b1b1b",
            font=("Segoe UI Semibold", 24),
        )
        style.configure(
            "Body.TLabel",
            background="#fffdf8",
            foreground="#364152",
            font=("Segoe UI", 11),
        )
        style.configure(
            "SidebarTitle.TLabel",
            background="#1f2a44",
            foreground="#f7f4ed",
            font=("Segoe UI Semibold", 20),
        )
        style.configure(
            "SidebarText.TLabel",
            background="#1f2a44",
            foreground="#c8d2e3",
            font=("Segoe UI", 10),
        )
        style.configure(
            "Accent.TButton",
            background="#c96f3d",
            foreground="#ffffff",
            borderwidth=0,
            focusthickness=3,
            focuscolor="#f4efe7",
            padding=(16, 10),
            font=("Segoe UI Semibold", 10),
        )
        style.map(
            "Accent.TButton",
            background=[("active", "#b86132"), ("pressed", "#9f5229")],
        )

        style.configure(
            "Status.TLabel",
            background="#fffdf8",
            foreground="#6a7280",
            font=("Consolas", 10),
        )

    def _build_layout(self) -> None:
        root = ttk.Frame(self, style="Root.TFrame", padding=18)
        root.pack(fill="both", expand=True)
        root.columnconfigure(1, weight=1)
        root.rowconfigure(0, weight=1)

        sidebar = ttk.Frame(root, style="Sidebar.TFrame", padding=20)
        sidebar.grid(row=0, column=0, sticky="nsew", padx=(0, 18))
        sidebar.configure(width=250)
        sidebar.grid_propagate(False)

        ttk.Label(sidebar, text="Starter", style="SidebarTitle.TLabel").pack(
            anchor="w"
        )
        ttk.Label(
            sidebar,
            text="Built with Tkinter so you can run it immediately on Windows.",
            style="SidebarText.TLabel",
            wraplength=190,
            justify="left",
        ).pack(anchor="w", pady=(8, 20))

        for label in ("Dashboard shell", "No extra deps", "Ready for expansion"):
            ttk.Label(sidebar, text=label, style="SidebarText.TLabel").pack(
                anchor="w", pady=4
            )

        panel = ttk.Frame(root, style="Panel.TFrame", padding=28)
        panel.grid(row=0, column=1, sticky="nsew")
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(3, weight=1)

        ttk.Label(panel, text="Python Desktop App", style="Title.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(
            panel,
            text=(
                "This version gives the user a proper typing area instead of a single "
                "placeholder field. Type directly into the editor below."
            ),
            style="Body.TLabel",
            wraplength=540,
            justify="left",
        ).grid(row=1, column=0, sticky="w", pady=(10, 20))

        controls = ttk.Frame(panel, style="Panel.TFrame")
        controls.grid(row=2, column=0, sticky="ew")
        controls.columnconfigure(0, weight=1)

        ttk.Label(
            controls,
            text="Type here:",
            style="Body.TLabel",
        ).grid(row=0, column=0, sticky="w", pady=(0, 8))

        actions = ttk.Frame(controls, style="Panel.TFrame")
        actions.grid(row=0, column=1, sticky="e", pady=(0, 8))

        ttk.Button(
            actions,
            text="Export Video",
            style="Accent.TButton",
            command=self._export_video,
        ).grid(row=0, column=0, sticky="e", padx=(0, 10))

        ttk.Button(
            actions,
            text="Clear Text",
            style="Accent.TButton",
            command=self._clear_text,
        ).grid(row=0, column=1, sticky="e")

        message_frame = ttk.Frame(panel, style="Panel.TFrame", padding=(0, 8, 0, 0))
        message_frame.grid(row=3, column=0, sticky="nsew")
        message_frame.columnconfigure(0, weight=1)
        message_frame.rowconfigure(0, weight=1)

        self._editor = tk.Text(
            message_frame,
            wrap="word",
            relief="flat",
            bg="#f8f1e8",
            fg="#1f2937",
            font=("Segoe UI", 12),
            padx=16,
            pady=16,
            insertbackground="#1f2937",
        )
        self._editor.grid(row=0, column=0, sticky="nsew")
        self._editor.insert("1.0", DEFAULT_TEXT)
        self._editor.bind("<<Modified>>", self._handle_text_modified)

        ttk.Label(panel, textvariable=self._status, style="Status.TLabel").grid(
            row=4, column=0, sticky="w", pady=(18, 0)
        )

        self._refresh_status()

    def _clear_text(self) -> None:
        self._editor.delete("1.0", "end")
        self._refresh_status()

    def _handle_text_modified(self, _event: tk.Event[tk.Text]) -> None:
        self._editor.edit_modified(False)
        self._refresh_status()

    def _refresh_status(self) -> None:
        content = self._editor.get("1.0", "end-1c")
        words = len(content.split()) if content.strip() else 0
        characters = len(content)
        self._status.set(f"{words} words, {characters} characters")

    def _export_video(self) -> None:
        content = self._editor.get("1.0", "end-1c")
        default_dir = Path.cwd() / "exports"
        default_dir.mkdir(parents=True, exist_ok=True)

        save_path = filedialog.asksaveasfilename(
            title="Export text as video",
            initialdir=default_dir,
            initialfile=self._build_default_filename(content),
            defaultextension=".mp4",
            filetypes=[("MP4 video", "*.mp4")],
        )
        if not save_path:
            self._status.set("Video export canceled.")
            return

        self._status.set("Rendering video...")
        self.update_idletasks()

        try:
            output = export_text_video(content, Path(save_path))
        except Exception as exc:
            self._status.set("Video export failed.")
            messagebox.showerror("Export failed", str(exc))
            return

        self._status.set(f"Video exported to {output.name}")
        webbrowser.open(output.resolve().as_uri())
        messagebox.showinfo("Export complete", f"Saved video to:\n{output}")

    def _build_default_filename(self, content: str) -> str:
        words = re.findall(r"[A-Za-z0-9']+", content.lower())
        base_words = words[:5] or ["typed", "text", "video"]
        slug = "-".join(base_words)
        timestamp = datetime.now().strftime("%Y%m%d-%H%M")
        return f"{slug}-{timestamp}.mp4"
