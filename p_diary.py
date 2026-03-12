import json
import os
import hashlib
import tkinter as tk
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog
from tkinter import scrolledtext


APP_DIR = Path("data")
USERS_FILE = APP_DIR / "users.json"


def ensure_app_storage() -> None:
    APP_DIR.mkdir(exist_ok=True)
    if not USERS_FILE.exists():
        USERS_FILE.write_text("{}", encoding="utf-8")


def hash_password(password: str, salt: bytes | None = None) -> tuple[str, str]:
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return salt.hex(), digest.hex()


def verify_password(password: str, salt_hex: str, expected_hash: str) -> bool:
    salt = bytes.fromhex(salt_hex)
    _, computed = hash_password(password, salt)
    return computed == expected_hash


class AuthManager:
    def __init__(self, users_file: Path):
        self.users_file = users_file

    def _read_users(self) -> dict:
        return json.loads(self.users_file.read_text(encoding="utf-8"))

    def _write_users(self, users: dict) -> None:
        self.users_file.write_text(json.dumps(users, indent=2), encoding="utf-8")

    def register(self, username: str, password: str) -> tuple[bool, str]:
        users = self._read_users()
        if username in users:
            return False, "User already exists. Please log in."

        salt, pwd_hash = hash_password(password)
        users[username] = {"salt": salt, "password_hash": pwd_hash}
        self._write_users(users)
        return True, "Registration successful. You can now log in."

    def login(self, username: str, password: str) -> tuple[bool, str]:
        users = self._read_users()
        user = users.get(username)
        if not user:
            return False, "User not found. Please register."

        if verify_password(password, user["salt"], user["password_hash"]):
            return True, "Login successful."
        return False, "Incorrect password."


@dataclass
class DiaryEntry:
    timestamp: str
    text: str


class DiaryStorage:
    @staticmethod
    def _entry_file(username: str) -> Path:
        return APP_DIR / f"{username}_entries.json"

    def load_entries(self, username: str) -> list[DiaryEntry]:
        file_path = self._entry_file(username)
        if not file_path.exists():
            return []

        raw_entries = json.loads(file_path.read_text(encoding="utf-8"))
        return [DiaryEntry(**entry) for entry in raw_entries]

    def save_entries(self, username: str, entries: list[DiaryEntry]) -> None:
        file_path = self._entry_file(username)
        serialized = [entry.__dict__ for entry in entries]
        file_path.write_text(json.dumps(serialized, indent=2), encoding="utf-8")


class PersonalDiary:
    def __init__(self, root: tk.Tk):
        ensure_app_storage()
        self.root = root
        self.root.title("Personal Diary")
        self.root.geometry("900x650")

        self.auth = AuthManager(USERS_FILE)
        self.storage = DiaryStorage()

        self.current_user: str | None = None
        self.entries: list[DiaryEntry] = []
        self.theme = "light"

        self.username_entry: tk.Entry | None = None
        self.password_entry: tk.Entry | None = None
        self.entry_text: scrolledtext.ScrolledText | None = None
        self.display_area: scrolledtext.ScrolledText | None = None

        self.create_login_screen()

    def clear_screen(self) -> None:
        self.root.config(menu="")
        for widget in self.root.winfo_children():
            widget.destroy()

    def create_login_screen(self) -> None:
        self.clear_screen()

        frame = tk.Frame(self.root)
        frame.pack(expand=True)

        tk.Label(frame, text="Welcome to Personal Diary", font=("Arial", 24, "bold")).pack(pady=15)
        tk.Label(frame, text="Username", font=("Arial", 12)).pack(anchor="w")
        self.username_entry = tk.Entry(frame, font=("Arial", 13), width=30)
        self.username_entry.pack(pady=6)

        tk.Label(frame, text="Password", font=("Arial", 12)).pack(anchor="w")
        self.password_entry = tk.Entry(frame, font=("Arial", 13), width=30, show="*")
        self.password_entry.pack(pady=6)

        button_row = tk.Frame(frame)
        button_row.pack(pady=12)
        tk.Button(button_row, text="Login", width=12, command=self.login).grid(row=0, column=0, padx=5)
        tk.Button(button_row, text="Register", width=12, command=self.register).grid(row=0, column=1, padx=5)

    def _auth_inputs(self) -> tuple[str, str]:
        username = self.username_entry.get().strip() if self.username_entry else ""
        password = self.password_entry.get().strip() if self.password_entry else ""
        return username, password

    def register(self) -> None:
        username, password = self._auth_inputs()
        if not username or not password:
            messagebox.showwarning("Registration Failed", "Username and password are required.")
            return

        ok, msg = self.auth.register(username, password)
        if ok:
            messagebox.showinfo("Registration", msg)
        else:
            messagebox.showerror("Registration", msg)

    def login(self) -> None:
        username, password = self._auth_inputs()
        if not username or not password:
            messagebox.showwarning("Login Failed", "Username and password are required.")
            return

        ok, msg = self.auth.login(username, password)
        if not ok:
            messagebox.showerror("Login", msg)
            return

        self.current_user = username
        self.entries = self.storage.load_entries(username)
        self.create_main_screen()

    def create_main_screen(self) -> None:
        self.clear_screen()

        menu_bar = tk.Menu(self.root)
        self.root.config(menu=menu_bar)

        file_menu = tk.Menu(menu_bar, tearoff=0)
        file_menu.add_command(label="Save Backup to Text", command=self.save_to_file)
        file_menu.add_command(label="Export as PDF", command=self.export_as_pdf)
        file_menu.add_separator()
        file_menu.add_command(label="Logout", command=self.logout)
        menu_bar.add_cascade(label="File", menu=file_menu)

        theme_menu = tk.Menu(menu_bar, tearoff=0)
        theme_menu.add_command(label="Light Theme", command=lambda: self.set_theme("light"))
        theme_menu.add_command(label="Dark Theme", command=lambda: self.set_theme("dark"))
        menu_bar.add_cascade(label="Theme", menu=theme_menu)

        tk.Label(self.root, text=f"Welcome, {self.current_user}", font=("Arial", 19, "bold")).pack(pady=10)

        self.entry_text = scrolledtext.ScrolledText(self.root, wrap=tk.WORD, width=90, height=9)
        self.entry_text.pack(pady=8)

        actions = tk.Frame(self.root)
        actions.pack(pady=5)
        tk.Button(actions, text="Save Entry", width=15, command=self.save_entry).grid(row=0, column=0, padx=4)
        tk.Button(actions, text="View All Entries", width=15, command=self.view_entries).grid(row=0, column=1, padx=4)
        tk.Button(actions, text="Search", width=15, command=self.search_entries).grid(row=0, column=2, padx=4)
        tk.Button(actions, text="Delete Last", width=15, command=self.delete_last_entry).grid(row=0, column=3, padx=4)

        self.display_area = scrolledtext.ScrolledText(self.root, wrap=tk.WORD, width=90, height=16, state=tk.DISABLED)
        self.display_area.pack(pady=10)

        self.apply_theme()

    def save_entry(self) -> None:
        text = self.entry_text.get("1.0", tk.END).strip() if self.entry_text else ""
        if not text:
            messagebox.showwarning("Warning", "No text entered.")
            return

        entry = DiaryEntry(timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"), text=text)
        self.entries.append(entry)
        self.storage.save_entries(self.current_user, self.entries)

        if self.entry_text:
            self.entry_text.delete("1.0", tk.END)

        messagebox.showinfo("Success", "Entry saved.")
        self.view_entries()

    def view_entries(self) -> None:
        if not self.display_area:
            return

        self.display_area.config(state=tk.NORMAL)
        self.display_area.delete("1.0", tk.END)

        if not self.entries:
            self.display_area.insert(tk.END, "No entries yet!")
        else:
            for idx, entry in enumerate(self.entries, 1):
                self.display_area.insert(tk.END, f"Entry {idx} - [{entry.timestamp}]\n{entry.text}\n\n")

        self.display_area.config(state=tk.DISABLED)

    def search_entries(self) -> None:
        if not self.display_area:
            return

        search_term = simpledialog.askstring("Search", "Enter a keyword:")
        if not search_term:
            return

        results = [e for e in self.entries if search_term.lower() in e.text.lower()]

        self.display_area.config(state=tk.NORMAL)
        self.display_area.delete("1.0", tk.END)
        if results:
            for entry in results:
                self.display_area.insert(tk.END, f"[{entry.timestamp}]\n{entry.text}\n\n")
        else:
            self.display_area.insert(tk.END, "No matching entries found.")
        self.display_area.config(state=tk.DISABLED)

    def delete_last_entry(self) -> None:
        if not self.entries:
            messagebox.showwarning("Warning", "No entries to delete.")
            return

        self.entries.pop()
        self.storage.save_entries(self.current_user, self.entries)
        self.view_entries()
        messagebox.showinfo("Success", "Deleted latest entry.")

    def save_to_file(self) -> None:
        if not self.entries:
            messagebox.showwarning("Warning", "No entries to save.")
            return

        file_path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text files", "*.txt")])
        if not file_path:
            return

        with open(file_path, "w", encoding="utf-8") as file:
            for entry in self.entries:
                file.write(f"[{entry.timestamp}]\n{entry.text}\n\n")

        messagebox.showinfo("Success", "Entries saved to file.")

    def export_as_pdf(self) -> None:
        try:
            from reportlab.pdfgen import canvas
        except ImportError:
            messagebox.showerror("Error", "ReportLab is not installed. Use: pip install reportlab")
            return

        if not self.entries:
            messagebox.showwarning("Warning", "No entries to export.")
            return

        file_path = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF files", "*.pdf")])
        if not file_path:
            return

        pdf = canvas.Canvas(file_path)
        pdf.setFont("Helvetica", 12)
        y = 800

        for entry in self.entries:
            lines = [f"[{entry.timestamp}]"] + entry.text.splitlines() + [""]
            for line in lines:
                if y < 60:
                    pdf.showPage()
                    pdf.setFont("Helvetica", 12)
                    y = 800
                pdf.drawString(50, y, line[:110])
                y -= 18

        pdf.save()
        messagebox.showinfo("Success", "Entries exported to PDF.")

    def logout(self) -> None:
        self.current_user = None
        self.entries = []
        self.create_login_screen()

    def set_theme(self, theme: str) -> None:
        self.theme = theme
        self.apply_theme()

    def apply_theme(self) -> None:
        bg = "#101217" if self.theme == "dark" else "#F6F6F6"
        fg = "#F0F0F0" if self.theme == "dark" else "#111111"

        self.root.configure(bg=bg)
        for widget in self.root.winfo_children():
            self._theme_widget(widget, bg, fg)

    def _theme_widget(self, widget: tk.Widget, bg: str, fg: str) -> None:
        try:
            if isinstance(widget, (tk.Frame, tk.LabelFrame)):
                widget.configure(bg=bg)
            elif isinstance(widget, tk.Label):
                widget.configure(bg=bg, fg=fg)
            elif isinstance(widget, tk.Button):
                widget.configure(bg="#2E2E2E" if self.theme == "dark" else "#FFFFFF", fg=fg)
            elif isinstance(widget, tk.Entry):
                widget.configure(bg="#1A1D24" if self.theme == "dark" else "white", fg=fg, insertbackground=fg)
            elif isinstance(widget, scrolledtext.ScrolledText):
                widget.configure(bg="#1A1D24" if self.theme == "dark" else "white", fg=fg, insertbackground=fg)
        except tk.TclError:
            pass

        for child in widget.winfo_children():
            self._theme_widget(child, bg, fg)


if __name__ == "__main__":
    root = tk.Tk()
    app = PersonalDiary(root)
    root.mainloop()
