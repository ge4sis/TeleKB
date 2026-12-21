import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import queue
import datetime
import os
import concurrent.futures
from ..config import Config
from ..db import Database
from ..telegram_service import TelegramService
from ..translator import Translator
from ..file_manager import FileManager
from ..text_utils import TextUtils
from .channel_window import ChannelWindow
from ..settings import Settings

class MainWindow:
    MAX_LOG_LINES = 1000
    LOG_BATCH_LIMIT = 100

    def __init__(self, root):
        self.root = root
        self.root.title("TeleKB")
        self.root.geometry("600x500")
        
        self.db = Database(Config.DB_PATH)
        self.telegram_service = TelegramService()
        self.translator = Translator()
        
        self.settings = Settings()
        if self.settings.get("max_image_size_mb") is None:
            self.settings.set("max_image_size_mb", Settings.DEFAULT_MAX_IMAGE_SIZE_MB)
        
        saved_output = self.settings.get("output_dir")
        default_output = os.path.join(os.getcwd(), "output")
        self.output_dir = tk.StringVar(value=saved_output if saved_output else default_output)
        self.max_image_size_mb = tk.StringVar(
            value=str(Settings.normalize_number(self.settings.get_max_image_size_mb()))
        )
        self.is_running = False
        self._closing = False
        self._queue_after_id = None
        self.log_queue = queue.Queue()
        self.channel_window = None
        
        self.create_widgets()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.check_queue()
        
        if not os.path.exists(self.output_dir.get()):
            os.makedirs(self.output_dir.get())
            
        self.sync_from_file()

    def create_widgets(self):
        frame_settings = ttk.LabelFrame(self.root, text="Settings", padding=10)
        frame_settings.pack(fill=tk.X, padx=10, pady=5)

        frame_dir = ttk.Frame(frame_settings)
        frame_dir.pack(fill=tk.X, pady=(0, 6))

        ttk.Label(frame_dir, text="Output Directory:", width=18).pack(side=tk.LEFT)

        self.entry_dir = ttk.Entry(frame_dir, textvariable=self.output_dir)
        self.entry_dir.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        self.entry_dir.bind("<FocusOut>", lambda e: self._save_output_dir_if_valid())
        self.entry_dir.bind("<Return>", lambda e: self._save_output_dir_if_valid())

        self.btn_browse = ttk.Button(frame_dir, text="Browse", command=self.browse_dir)
        self.btn_browse.pack(side=tk.RIGHT)

        frame_img = ttk.Frame(frame_settings)
        frame_img.pack(fill=tk.X)

        ttk.Label(frame_img, text="Max Image Size (MB):", width=18).pack(side=tk.LEFT)

        self.spin_max_image_size = ttk.Spinbox(
            frame_img,
            from_=0,
            to=100,
            increment=1,
            width=8,
            textvariable=self.max_image_size_mb,
            command=self._save_max_image_size_if_valid,
        )
        self.spin_max_image_size.pack(side=tk.LEFT, padx=(0, 8))
        self.spin_max_image_size.bind("<FocusOut>", lambda e: self._save_max_image_size_if_valid())
        self.spin_max_image_size.bind("<Return>", lambda e: self._save_max_image_size_if_valid())

        ttk.Label(frame_img, text="(Default: 5, 0 = Disable)").pack(side=tk.LEFT)
        
        frame_controls = ttk.Frame(self.root, padding=10)
        frame_controls.pack(fill=tk.X, padx=10, pady=5)
        
        self.btn_run = ttk.Button(frame_controls, text="Run Collection", command=self.start_collection)
        self.btn_run.pack(side=tk.LEFT, padx=(0, 10))
        
        self.btn_channels = ttk.Button(frame_controls, text="Channel Management", command=self.open_channel_window)
        self.btn_channels.pack(side=tk.LEFT)
        
        self.lbl_status = ttk.Label(frame_controls, text="Ready")
        self.lbl_status.pack(side=tk.RIGHT)
        
        frame_log = ttk.LabelFrame(self.root, text="Logs", padding=10)
        frame_log.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        self.txt_log = tk.Text(frame_log, state=tk.DISABLED, wrap=tk.WORD)
        scrollbar = ttk.Scrollbar(frame_log, orient=tk.VERTICAL, command=self.txt_log.yview)
        self.txt_log.configure(yscrollcommand=scrollbar.set)
        
        self.txt_log.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    def browse_dir(self):
        d = filedialog.askdirectory()
        if d:
            self.output_dir.set(d)
            self.settings.set("output_dir", d)
            self.sync_from_file()

    def log(self, message):
        self.log_queue.put(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] {message}")

    def check_queue(self):
        if self._closing:
            return

        batch = []
        for _ in range(self.LOG_BATCH_LIMIT):
            try:
                batch.append(self.log_queue.get_nowait())
            except queue.Empty:
                break

        if batch:
            self.txt_log.configure(state=tk.NORMAL)
            self.txt_log.insert(tk.END, "\n".join(batch) + "\n")
            total_lines = int(self.txt_log.index("end-1c").split(".")[0])
            if total_lines > self.MAX_LOG_LINES:
                excess = total_lines - self.MAX_LOG_LINES
                self.txt_log.delete("1.0", f"{excess + 1}.0")
            self.txt_log.see(tk.END)
            self.txt_log.configure(state=tk.DISABLED)

        if not self.log_queue.empty():
            delay_ms = 50
        elif self.is_running:
            delay_ms = 100
        else:
            delay_ms = 250
        self._queue_after_id = self.root.after(delay_ms, self.check_queue)

    def on_close(self):
        self._closing = True
        if self._queue_after_id is not None:
            try:
                self.root.after_cancel(self._queue_after_id)
            except tk.TclError:
                pass
            self._queue_after_id = None
        try:
            self.telegram_service.close()
        except Exception as e:
            print(f"Error closing Telegram service: {e}")
        try:
            self.db.close()
        except Exception as e:
            print(f"Error closing database: {e}")
        self.root.destroy()

    def open_channel_window(self):
        if self.channel_window is not None:
            try:
                if self.channel_window.top.winfo_exists():
                    self.channel_window.top.lift()
                    self.channel_window.top.attributes('-topmost', True)
                    self.channel_window.top.after(100, lambda: self.channel_window.top.attributes('-topmost', False))
                    return
            except tk.TclError:
                self.channel_window = None
                
        self.channel_window = ChannelWindow(self.root, self.db, self.telegram_service)

    def _save_output_dir_if_valid(self):
        out_dir = self.output_dir.get().strip()
        if out_dir and out_dir != self.settings.get("output_dir"):
            self.settings.set("output_dir", out_dir)

    def _save_max_image_size_if_valid(self):
        parsed = Settings.parse_max_image_size_mb(self.max_image_size_mb.get().strip())
        if parsed is not None:
            normalized = Settings.normalize_number(parsed)
            self.max_image_size_mb.set(str(normalized))
            self.settings.set("max_image_size_mb", normalized)

    def _set_running_ui_state(self, running: bool):
        btn_state = tk.DISABLED if running else tk.NORMAL
        self.btn_run.configure(state=btn_state)
        self.btn_channels.configure(state=btn_state)
        self.entry_dir.configure(state=btn_state)
        self.btn_browse.configure(state=btn_state)
        self.spin_max_image_size.configure(state=btn_state)

    def start_collection(self):
        if self.is_running:
            return

        out_dir = self.output_dir.get().strip()
        if not out_dir:
            messagebox.showerror("Invalid Setting", "Please specify an Output Directory.")
            return
        try:
            os.makedirs(out_dir, exist_ok=True)
        except OSError as e:
            messagebox.showerror("Invalid Setting", f"Cannot access Output Directory:\n{e}")
            return

        parsed_limit = Settings.parse_max_image_size_mb(self.max_image_size_mb.get().strip())
        if parsed_limit is None:
            messagebox.showerror(
                "Invalid Setting",
                "Max Image Size (MB) must be 0 (disable) or a positive number."
            )
            return

        normalized_limit = Settings.normalize_number(parsed_limit)
        self.output_dir.set(out_dir)
        self.max_image_size_mb.set(str(normalized_limit))
        self.settings.set("output_dir", out_dir)
        self.settings.set("max_image_size_mb", normalized_limit)
            
        self.is_running = True
        self._set_running_ui_state(True)
        self.lbl_status.config(text="Running...")
        self.log("Starting collection...")
        
        threading.Thread(target=self.run_collection_thread, args=(out_dir,), daemon=True).start()

    def run_collection_thread(self, out_dir: str):
        try:
            self.log("Connecting to Telegram...")
            
            def _request_ui_input(prompt_type):
                f = concurrent.futures.Future()
                self.root.after(0, lambda: self._show_login_dialog(prompt_type, f))
                return f.result()

            phone_cb = lambda: _request_ui_input("phone")
            code_cb = lambda: _request_ui_input("code")
            pw_cb = lambda: _request_ui_input("password")
            
            connected = self.telegram_service.connect(
                phone_callback=phone_cb,
                code_callback=code_cb,
                password_callback=pw_cb
            )
            
            if not connected:
                self.log("Login failed or cancelled.")
                return

            max_image_size_mb = self.settings.get_max_image_size_mb()
            max_image_bytes = int(max_image_size_mb * 1024 * 1024)
            if max_image_size_mb == 0:
                self.log("Image download disabled (Max Image Size: 0 MB).")
            else:
                self.log(f"Image size limit: {max_image_size_mb:g} MB")

            channels = self.db.get_channels(only_enabled=True)
            if not channels:
                self.log("No enabled channels found.")
                return

            total_channels = len(channels)
            processed_count = 0
            
            for ch in channels:
                ch_id = ch['channel_id']
                ch_title = ch['title']
                ch_username = ch['username'] if 'username' in ch.keys() else None
                last_id = ch['last_message_id']
                
                messages, remote_title = self.telegram_service.fetch_messages(ch_id, min_id=last_id)
                
                if remote_title and remote_title != ch_title:
                    self.log(f"  [Channel Title Updated] '{ch_title}' -> '{remote_title}'")
                    self.db.update_channel_title(ch_id, remote_title)
                    ch_title = remote_title

                self.log(f"Processing channel: {ch_title} (Last ID: {last_id})")
                self.log(f"  Found {len(messages)} new messages.")
                
                if not messages:
                    processed_count += 1
                    continue
                    
                max_id = last_id
                success_count = 0
                pending_commits = 0
                
                for msg in messages:
                    text = msg.message
                    msg_id = msg.id
                    
                    if not text: 
                        continue

                    if self.db.is_message_processed(ch_id, msg_id):
                        if msg_id > max_id:
                            max_id = msg_id
                        continue
                        
                    # Convert to Markdown for preserving links
                    # We pass msg.entities to helper
                    original_markdown = TextUtils.convert_entities_to_markdown(text, msg.entities)
                        
                    is_kr = TextUtils.is_korean(text)
                    translated = ""
                    
                    if not is_kr:
                        self.log(f"    Translating msg {msg_id}...")
                        translated = self.translator.translate_to_korean(text)
                        if not translated:
                            self.log(f"    Translation failed for {msg_id}. Saving original.")
                    else:
                        self.log(f"    Skipping translation for {msg_id} (Korean detected).")
                    
                    image_paths = []
                    image_notices = []
                    if msg.photo and max_image_size_mb > 0:
                        plan = TelegramService.select_photo_size(msg.photo, max_image_bytes)
                        msg_link = f"https://t.me/{ch_username}/{msg_id}" if ch_username else None
                        status = plan["status"]

                        if status == "skipped":
                            orig_mb = plan["original_bytes"] / (1024 * 1024)
                            smallest_mb = plan["smallest_bytes"] / (1024 * 1024)
                            self.log(
                                f"    Skipping image for {msg_id}: smallest usable size ({smallest_mb:.2f} MB) "
                                f"exceeds {max_image_size_mb:g} MB limit (original: {orig_mb:.2f} MB)."
                            )
                            notice = (
                                f"이미지 다운로드 생략: 용량 제한({max_image_size_mb:g}MB)을 초과하며 "
                                f"대체 가능한 작은 버전을 찾지 못했습니다. (원본: {orig_mb:.2f} MB, 최소: {smallest_mb:.2f} MB)"
                            )
                            if msg_link:
                                notice += f" - [원본 메시지 보기]({msg_link})"
                            image_notices.append(notice)
                        elif status == "no_usable_size":
                            self.log(f"    Skipping image for {msg_id}: no usable photo size found.")
                            notice = "이미지 다운로드 생략: 다운로드 가능한 이미지 크기 정보를 찾지 못했습니다."
                            if msg_link:
                                notice += f" - [원본 메시지 보기]({msg_link})"
                            image_notices.append(notice)
                        else:
                            # Use same date logic as FileManager
                            sub_folder = FileManager.get_target_directory_name(msg.date)
                            images_dir = os.path.join(out_dir, sub_folder, "images")

                            if not os.path.exists(images_dir):
                                os.makedirs(images_dir)

                            # Use msg_id for unique filename
                            img_filename = f"{ch_id}_{msg_id}.jpg"
                            img_path = os.path.join(images_dir, img_filename)

                            orig_mb = plan["original_bytes"] / (1024 * 1024)
                            sel_mb = plan["selected_bytes"] / (1024 * 1024)
                            if status == "downsized":
                                self.log(
                                    f"    Original image for {msg_id} ({orig_mb:.2f} MB) exceeds {max_image_size_mb:g} MB. "
                                    f"Downloading smaller version ({sel_mb:.2f} MB)..."
                                )
                            else:
                                self.log(f"    Downloading image for {msg_id} ({sel_mb:.2f} MB)...")

                            downloaded_path = self.telegram_service.download_media(
                                msg, img_path, thumb=plan["thumb_type"]
                            )

                            if downloaded_path:
                                image_paths.append(downloaded_path)
                            else:
                                self.log(f"    Image download failed for {msg_id}")
                    
                    try:
                        fpath = FileManager.save_markdown(
                            channel_name=ch_title,
                            message_text=original_markdown, # Pass markdown here
                            translated_text=translated,
                            message_id=msg_id,
                            message_date=msg.date,
                            output_dir=out_dir,
                            is_korean_skipped=is_kr,
                            image_paths=image_paths,
                            image_notices=image_notices
                        )

                        self.db.save_message_log(ch_id, msg_id, fpath, commit=False)
                        success_count += 1
                        pending_commits += 1
                        if msg_id > max_id:
                            max_id = msg_id
                        if pending_commits >= 10:
                            self.db.update_last_message_id(ch_id, max_id, commit=True)
                            pending_commits = 0
                    except Exception as e:
                        self.log(f"    Error saving file for {msg_id}: {e}")
                
                if max_id > last_id:
                    self.db.update_last_message_id(ch_id, max_id, commit=True)
                    self.log(f"  Updated last_message_id to {max_id}")
                elif pending_commits > 0:
                    self.db.commit()
                
                processed_count += 1
                
        except Exception as e:
            self.log(f"Critical Error: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.telegram_service.disconnect()
            self.finish_collection()

    def finish_collection(self):
        self.is_running = False
        if self._closing:
            return
        def _update():
            if self._closing:
                return
            self._set_running_ui_state(False)
            self.lbl_status.config(text="Ready")
            self.log("Collection finished.")
            self.sync_to_file()
        try:
            self.root.after(0, _update)
        except tk.TclError:
            pass

    def sync_from_file(self):
        output_path = self.output_dir.get()
        if not output_path or not os.path.exists(output_path):
            return
        
        self.log("Checking for sync state file...")
        sync_data = FileManager.load_sync_state(output_path)
        if sync_data:
            try:
                self.db.update_from_sync_data(sync_data)
                self.log(f"Synced {len(sync_data)} channels from sync_state.json.")
            except Exception as e:
                self.log(f"Error updating from sync file: {e}")
        else:
             self.log("No sync file found or file is empty.")

    def sync_to_file(self):
        output_path = self.output_dir.get()
        if not output_path or not os.path.exists(output_path):
            return
        
        try:
            sync_data = self.db.get_sync_data()
            FileManager.save_sync_state(sync_data, output_path)
            self.log("State saved to sync_state.json.")
        except Exception as e:
            self.log(f"Error saving sync state: {e}")

    def _show_login_dialog(self, prompt_type, future):
        dialog = tk.Toplevel(self.root)
        dialog.title("Telegram Login")
        dialog.geometry("400x150")
        
        lbl = ttk.Label(dialog, text="")
        lbl.pack(pady=10)
        
        entry = ttk.Entry(dialog)
        entry.pack(pady=5, padx=20, fill=tk.X)
        
        if prompt_type == "phone":
            lbl.config(text="Enter Phone (e.g. +82...):")
        elif prompt_type == "code":
            lbl.config(text="Enter Code:")
        elif prompt_type == "password":
            lbl.config(text="Enter Password:")
            entry.config(show="*")
            
        def submit():
            val = entry.get().strip()
            if val:
                future.set_result(val)
                dialog.destroy()
                
        entry.bind('<Return>', lambda e: submit())
        entry.focus_set()
        
        btn = ttk.Button(dialog, text="Submit", command=submit)
        btn.pack(pady=10)
        
        dialog.lift()
        dialog.attributes('-topmost', True)
        
        def on_close():
             if not future.done():
                 future.set_result("")
             dialog.destroy()
        dialog.protocol("WM_DELETE_WINDOW", on_close)
