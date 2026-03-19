import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import subprocess
import os
import json
import threading
import re
import sys

CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")

def get_bundle_dir():
    if getattr(sys, 'frozen', False):
        # Running as a PyInstaller bundle
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))

class YtDlpGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Youtube Downloader - yt-dlp GUI")
        self.root.geometry("650x620")

        # Variables
        self.url_var = tk.StringVar()
        self.save_path_var = tk.StringVar(value=os.getcwd())
        self.include_id_var = tk.BooleanVar(value=False)
        self.include_view_count_var = tk.BooleanVar(value=False)
        self.is_running = False

        # Load saved settings
        self.load_settings()

        # Save settings whenever a variable changes
        self.save_path_var.trace_add("write", lambda *args: self.save_settings())
        self.include_id_var.trace_add("write", lambda *args: self.save_settings())
        self.include_view_count_var.trace_add("write", lambda *args: self.save_settings())

        # Handle window closure
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        # UI Elements
        # URL Input
        tk.Label(root, text="YouTube URL (Video or Playlist):").pack(pady=(10, 0))
        tk.Entry(root, textvariable=self.url_var, width=72).pack(pady=5)

        # Save Path Input
        tk.Label(root, text="Save Location:").pack(pady=(5, 0))
        path_frame = tk.Frame(root)
        path_frame.pack(pady=5)
        tk.Entry(path_frame, textvariable=self.save_path_var, width=60).pack(side=tk.LEFT, padx=(0, 5))
        tk.Button(path_frame, text="Browse", command=self.browse_folder).pack(side=tk.LEFT)

        # Options
        options_frame = tk.LabelFrame(root, text="Options")
        options_frame.pack(pady=5, padx=20, fill="x")
        tk.Checkbutton(options_frame, text="Include ID", variable=self.include_id_var).pack(side=tk.LEFT, padx=10)
        tk.Checkbutton(options_frame, text="Include View Count", variable=self.include_view_count_var).pack(side=tk.LEFT, padx=10)

        # Action Buttons
        button_frame = tk.Frame(root)
        button_frame.pack(pady=10)

        self.btn_video = tk.Button(button_frame, text="Download Video (MP4 720p+)", command=self.download_video, bg="#e74c3c", fg="white", width=25)
        self.btn_video.grid(row=0, column=0, padx=5, pady=5)
        self.btn_playlist = tk.Button(button_frame, text="Download Playlist (MP3)", command=self.download_playlist_mp3, bg="#2ecc71", fg="white", width=25)
        self.btn_playlist.grid(row=0, column=1, padx=5, pady=5)
        self.btn_single = tk.Button(button_frame, text="Download Single (MP3)", command=self.download_single_mp3, bg="#3498db", fg="white", width=25)
        self.btn_single.grid(row=1, column=0, padx=5, pady=5)
        self.btn_update = tk.Button(button_frame, text="Update yt-dlp", command=self.update_ytdlp, bg="#95a5a6", fg="white", width=25)
        self.btn_update.grid(row=1, column=1, padx=5, pady=5)

        # Progress Bar
        progress_frame = tk.Frame(root)
        progress_frame.pack(pady=(5, 0), padx=20, fill="x")
        tk.Label(progress_frame, text="Progress:").pack(side=tk.LEFT)
        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var, maximum=100, length=400)
        self.progress_bar.pack(side=tk.LEFT, padx=10, fill="x", expand=True)
        self.progress_pct_var = tk.StringVar(value="0%")
        tk.Label(progress_frame, textvariable=self.progress_pct_var, width=6).pack(side=tk.LEFT)

        # Status Label
        self.status_var = tk.StringVar(value="Ready")
        tk.Label(root, textvariable=self.status_var, fg="blue").pack(pady=(3, 0))

        # Log Textbox
        log_frame = tk.LabelFrame(root, text="yt-dlp Output Log")
        log_frame.pack(pady=5, padx=20, fill="both", expand=True)

        self.log_text = tk.Text(log_frame, height=12, wrap="word", bg="#1e1e1e", fg="#d4d4d4",
                                font=("Consolas", 9), state="disabled")
        scrollbar = tk.Scrollbar(log_frame, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        self.log_text.pack(side=tk.LEFT, fill="both", expand=True)
        scrollbar.pack(side=tk.RIGHT, fill="y")

        # Clear Log Button
        tk.Button(root, text="Clear Log", command=self.clear_log, bg="#7f8c8d", fg="white", width=12).pack(pady=(2, 8))

    def browse_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.save_path_var.set(folder)

    def load_settings(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    settings = json.load(f)
                    if "save_path" in settings and os.path.exists(settings["save_path"]):
                        self.save_path_var.set(settings["save_path"])
                    if "include_id" in settings:
                        self.include_id_var.set(settings["include_id"])
                    if "include_view_count" in settings:
                        self.include_view_count_var.set(settings["include_view_count"])
            except Exception as e:
                print(f"Error loading settings: {e}")

    def save_settings(self):
        settings = {
            "save_path": self.save_path_var.get(),
            "include_id": self.include_id_var.get(),
            "include_view_count": self.include_view_count_var.get()
        }
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(settings, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving settings: {e}")

    def on_closing(self):
        self.save_settings()
        self.root.destroy()

    def get_output_template(self, is_playlist=False):
        components = []
        if self.include_view_count_var.get():
            # View count bật: đặt ở đầu, bỏ playlist_index
            components.append("%(view_count)s")
        elif is_playlist:
            # View count tắt + playlist: giữ số thứ tự như cũ
            components.append("%(playlist_index)s")
        components.append("%(title)s")
        if self.include_id_var.get():
            components.append("%(id)s")
        template = "_".join(components)
        return template + ".%(ext)s"

    def get_ytdlp_path(self):
        bundle_dir = get_bundle_dir()
        # Ưu tiên tìm ở thư mục gốc (để user dễ dàng thay thế/update)
        local_path = os.path.join(bundle_dir, "yt-dlp.exe")
        if os.path.exists(local_path):
            return local_path
        # Sau đó tìm trong thư mục _internal (mặc định của PyInstaller 6)
        internal_path = os.path.join(bundle_dir, "_internal", "yt-dlp.exe")
        if os.path.exists(internal_path):
            return internal_path
        return "yt-dlp"

    def get_ffmpeg_path(self):
        bundle_dir = get_bundle_dir()
        # Kiểm tra ở thư mục gốc
        ffmpeg_bin = os.path.join(bundle_dir, "ffmpeg.exe")
        if os.path.exists(ffmpeg_bin):
            return os.path.dirname(ffmpeg_bin)
        # Kiểm tra ở thư mục _internal
        internal_ffmpeg = os.path.join(bundle_dir, "_internal", "ffmpeg.exe")
        if os.path.exists(internal_ffmpeg):
            return os.path.dirname(internal_ffmpeg)
        return None

    def append_log(self, text):
        """Thread-safe: append text to log textbox."""
        def _append():
            self.log_text.configure(state="normal")
            self.log_text.insert(tk.END, text + "\n")
            self.log_text.see(tk.END)
            self.log_text.configure(state="disabled")
        self.root.after(0, _append)

    def update_progress(self, pct):
        """Thread-safe: update progress bar."""
        def _update():
            self.progress_var.set(pct)
            self.progress_pct_var.set(f"{pct:.1f}%")
        self.root.after(0, _update)

    def set_status(self, text):
        self.root.after(0, lambda: self.status_var.set(text))

    def set_buttons_state(self, state):
        def _set():
            for btn in [self.btn_video, self.btn_playlist, self.btn_single, self.btn_update]:
                btn.config(state=state)
        self.root.after(0, _set)

    def clear_log(self):
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", tk.END)
        self.log_text.configure(state="disabled")
        self.progress_var.set(0)
        self.progress_pct_var.set("0%")
        self.status_var.set("Ready")

    def run_command(self, cmd):
        if self.is_running:
            messagebox.showwarning("Busy", "A task is already running. Please wait.")
            return

        self.is_running = True
        self.set_buttons_state("disabled")
        self.set_status("Downloading...")
        self.update_progress(0)
        self.append_log("=" * 55)
        self.append_log(f"Command: {' '.join(cmd)}")
        self.append_log("=" * 55)

        def worker():
            try:
                startupinfo = None
                if os.name == 'nt':
                    startupinfo = subprocess.STARTUPINFO()
                    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                    startupinfo.wShowWindow = 0  # SW_HIDE

                process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    startupinfo=startupinfo,
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
                )

                # Pattern: [download]  45.3% of  12.34MiB at  1.23MiB/s ETA 00:05
                pct_pattern = re.compile(r'\[download\]\s+([\d.]+)%')

                for line in process.stdout:
                    line = line.rstrip()
                    if line:
                        self.append_log(line)
                        m = pct_pattern.search(line)
                        if m:
                            pct = float(m.group(1))
                            self.update_progress(pct)

                process.wait()
                if process.returncode == 0:
                    self.update_progress(100)
                    self.set_status("Done! ✔")
                    self.append_log("✔ Finished successfully.")
                else:
                    self.set_status(f"Finished with errors (code {process.returncode}).")
                    self.append_log(f"✘ Exited with code {process.returncode}.")
            except Exception as e:
                self.append_log(f"Error: {e}")
                self.set_status("Error occurred.")
            finally:
                self.is_running = False
                self.set_buttons_state("normal")

        thread = threading.Thread(target=worker, daemon=True)
        thread.start()

    def download_video(self):
        url = self.url_var.get()
        if not url:
            messagebox.showwarning("Warning", "Please enter a URL")
            return
        save_path = self.save_path_var.get()
        template_str = self.get_output_template(is_playlist=False)
        output_template = os.path.join(save_path, template_str)
        cmd = [
            self.get_ytdlp_path(),
            "--ignore-config",
            "--no-playlist",
            "--output-na-placeholder", "",
            "-f", "best[height>=720][ext=mp4]+ba[ext=m4a]",
            "--merge-output-format", "mp4",
            "-o", output_template,
        ]
        
        ffmpeg_path = self.get_ffmpeg_path()
        if ffmpeg_path:
            cmd.extend(["--ffmpeg-location", ffmpeg_path])
            
        cmd.append(url)
        self.run_command(cmd)

    def download_playlist_mp3(self):
        url = self.url_var.get()
        if not url:
            messagebox.showwarning("Warning", "Please enter a URL")
            return
        save_path = self.save_path_var.get()
        template_str = self.get_output_template(is_playlist=True)
        output_template = os.path.join(save_path, template_str)
        cmd = [
            self.get_ytdlp_path(),
            "--ignore-config",
            "-f", "ba",
            "-x",
            "--audio-format", "mp3",
            "-o", output_template,
        ]
        
        ffmpeg_path = self.get_ffmpeg_path()
        if ffmpeg_path:
            cmd.extend(["--ffmpeg-location", ffmpeg_path])
            
        cmd.append(url)
        self.run_command(cmd)

    def download_single_mp3(self):
        url = self.url_var.get()
        if not url:
            messagebox.showwarning("Warning", "Please enter a URL")
            return
        save_path = self.save_path_var.get()
        template_str = self.get_output_template(is_playlist=False)
        output_template = os.path.join(save_path, template_str)
        cmd = [
            self.get_ytdlp_path(),
            "--ignore-config",
            "--no-playlist",
            "--output-na-placeholder", "",
            "-f", "ba",
            "-x",
            "--audio-format", "mp3",
            "-o", output_template,
        ]
        
        ffmpeg_path = self.get_ffmpeg_path()
        if ffmpeg_path:
            cmd.extend(["--ffmpeg-location", ffmpeg_path])
            
        cmd.append(url)
        self.run_command(cmd)

    def update_ytdlp(self):
        cmd = [self.get_ytdlp_path(), "--update"]
        self.run_command(cmd)

if __name__ == "__main__":
    root = tk.Tk()
    app = YtDlpGUI(root)
    root.mainloop()
