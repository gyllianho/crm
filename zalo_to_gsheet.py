#!/usr/bin/env python3
"""
Zalo Order ID Extractor → Google Sheet
Watches Zalo image folder → extracts Order ID via Claude Vision → appends to Google Sheet (live).

Setup:
  1. pip install gspread google-auth watchdog anthropic
  2. Google Cloud Console → enable Sheets API + Drive API → create Service Account → download credentials.json
  3. Share your Google Sheet with the service account email (Editor role)
  4. Set env vars:
       export ANTHROPIC_API_KEY='your-key'
       export GOOGLE_CREDS_PATH='/path/to/credentials.json'
       export SHEET_ID='your-google-sheet-id'
  5. Run: python3 zalo_to_gsheet.py
"""

import os
import time
import base64
import anthropic
import gspread
from datetime import datetime
from google.oauth2.service_account import Credentials
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# ── CONFIG ──────────────────────────────────────────────────────────────────
WATCH_FOLDER = os.path.expanduser(
    "~/Library/Application Support/ZaloData/media/1932550096595670205"
    "/ZaloDownloads/picture/8103874164117215514"
)
GOOGLE_CREDS_PATH = os.environ.get(
    "GOOGLE_CREDS_PATH",
    os.path.expanduser("~/Desktop/event/credentials.json"),
)
SHEET_ID = os.environ.get("SHEET_ID", "")
SHEET_NAME = "Beerfest Orders"
SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
CLAUDE_MODEL = "claude-opus-4-7"

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]
# ─────────────────────────────────────────────────────────────────────────────

_sheet_cache = None


def get_sheet():
    """Return cached gspread worksheet handle."""
    global _sheet_cache
    if _sheet_cache is None:
        creds = Credentials.from_service_account_file(GOOGLE_CREDS_PATH, scopes=SCOPES)
        client = gspread.authorize(creds)
        spreadsheet = client.open_by_key(SHEET_ID)
        try:
            _sheet_cache = spreadsheet.worksheet(SHEET_NAME)
        except gspread.WorksheetNotFound:
            _sheet_cache = spreadsheet.add_worksheet(title=SHEET_NAME, rows=1000, cols=4)
    return _sheet_cache


def init_sheet():
    """Ensure header row exists."""
    sheet = get_sheet()
    header = sheet.row_values(1)
    if not header:
        sheet.append_row(["#", "Order ID", "Filename", "Extracted At"])
        print("✅ Header row created")
    print(f"✅ Google Sheet ready: {SHEET_NAME}")


def get_existing_files() -> set:
    """Read filenames already in the sheet to avoid duplicate processing."""
    sheet = get_sheet()
    try:
        records = sheet.get_all_records()
        return {row.get("Filename", "") for row in records if row.get("Filename")}
    except Exception:
        return set()


def append_to_sheet(order_id: str, filename: str):
    """Append a new row to the Google Sheet."""
    sheet = get_sheet()
    row_num = len(sheet.get_all_values())  # current row count = next row number
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    sheet.append_row([row_num, order_id, filename, timestamp])
    print(f"  ✅ Saved → Order ID: {order_id}")


def extract_order_id(image_path: str) -> str:
    """Send image to Claude Vision API and extract the Order ID."""
    client = anthropic.Anthropic()

    with open(image_path, "rb") as f:
        image_data = base64.standard_b64encode(f.read()).decode("utf-8")

    ext = os.path.splitext(image_path)[1].lower()
    media_type_map = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
    }
    media_type = media_type_map.get(ext, "image/jpeg")

    message = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=256,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": media_type,
                            "data": image_data,
                        },
                    },
                    {
                        "type": "text",
                        "text": (
                            "Look at this order screenshot. Find the order ID. "
                            "It may be labeled 'Order ID' (e.g. 29036-705240028) "
                            "or 'Mã đơn hàng' (e.g. 2605073378FE). "
                            "Return ONLY the order ID value itself. "
                            "No extra text, no label, just the ID."
                        ),
                    },
                ],
            }
        ],
    )
    return message.content[0].text.strip()


def process_image(image_path: str):
    """Full pipeline: image → OCR → Google Sheet."""
    filename = os.path.basename(image_path)
    print(f"\n📸 New image: {filename}")
    print("  🔍 Extracting Order ID...")

    try:
        order_id = extract_order_id(image_path)
        if not order_id or len(order_id) < 3:
            print(f"  ⚠️  No Order ID found in {filename}")
            return
        append_to_sheet(order_id, filename)
    except Exception as e:
        print(f"  ❌ Error processing {filename}: {e}")


class ImageHandler(FileSystemEventHandler):
    def __init__(self):
        self.processed = set()

    def _handle(self, path: str):
        ext = os.path.splitext(path)[1].lower()
        if ext in SUPPORTED_EXTS and path not in self.processed:
            self.processed.add(path)
            time.sleep(1)  # wait for file write to finish
            process_image(path)

    def on_created(self, event):
        if not event.is_directory:
            self._handle(event.src_path)

    def on_moved(self, event):
        self._handle(event.dest_path)


def scan_existing_images():
    """Process any images already in the folder that haven't been added to the sheet."""
    if not os.path.exists(WATCH_FOLDER):
        print(f"❌ Folder not found: {WATCH_FOLDER}")
        return

    existing_files = get_existing_files()
    images = [
        f for f in os.listdir(WATCH_FOLDER)
        if os.path.splitext(f)[1].lower() in SUPPORTED_EXTS
        and f not in existing_files
    ]

    if images:
        print(f"📂 Found {len(images)} existing image(s) to process...")
        for img in images:
            process_image(os.path.join(WATCH_FOLDER, img))
    else:
        print("📂 No new existing images to process.")


def main():
    print("=" * 60)
    print("  Zalo Order ID Extractor → Google Sheet")
    print("=" * 60)
    print(f"📁 Watching     : {WATCH_FOLDER}")
    print(f"📊 Sheet ID     : {SHEET_ID}")
    print(f"📋 Sheet name   : {SHEET_NAME}")
    print(f"🔑 Google creds : {GOOGLE_CREDS_PATH}")
    print()

    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("❌ ANTHROPIC_API_KEY not set!")
        return
    if not SHEET_ID:
        print("❌ SHEET_ID not set! export SHEET_ID='...'")
        return
    if not os.path.exists(GOOGLE_CREDS_PATH):
        print(f"❌ Google credentials not found at: {GOOGLE_CREDS_PATH}")
        return

    init_sheet()
    scan_existing_images()

    handler = ImageHandler()
    observer = Observer()
    observer.schedule(handler, WATCH_FOLDER, recursive=False)
    observer.start()
    print(f"\n👀 Watching for new images... (Press Ctrl+C to stop)\n")

    try:
        while True:
            time.sleep(2)
    except KeyboardInterrupt:
        observer.stop()
        print("\n\n🛑 Stopped. Check your Google Sheet!")

    observer.join()


if __name__ == "__main__":
    main()
