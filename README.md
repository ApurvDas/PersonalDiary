# Personal Diary Application

A Python/Tkinter desktop diary application with secure authentication, per-user data storage, search, and export support.

## What's improved in this version

- **Stronger password security** using PBKDF2-HMAC-SHA256 with unique per-user salts.
- **Structured data storage** under `data/`:
  - `data/users.json` stores user credentials metadata.
  - `data/<username>_entries.json` stores diary entries.
- **Cleaner diary model** with timestamp + text stored as structured records.
- **Improved writing workflow**:
  - Save entry
  - View all entries
  - Search entries
  - Delete latest entry
- **Improved theme handling** for both light and dark modes.
- **Safer file handling** with UTF-8 read/write and basic state checks.

## Features

1. **User Authentication**
   - Login and registration.
   - Passwords hashed with PBKDF2-HMAC-SHA256 + random salt.

2. **Diary Management**
   - Add timestamped entries.
   - View all entries.
   - Search by keyword.
   - Delete the latest entry.

3. **Export / Backup**
   - Save backup to `.txt`.
   - Export as `.pdf` (requires `reportlab`).

4. **Theme Customization**
   - Switch between light and dark themes.

## Requirements

- Python 3.10+
- Tkinter (usually included with Python)
- Optional for PDF export: `reportlab`

Install optional dependency:

```bash
pip install reportlab
```

## Run

```bash
python p_diary.py
```

## Data files

App data is generated automatically in:

- `data/users.json`
- `data/*_entries.json`
