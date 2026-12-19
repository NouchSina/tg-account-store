# d:\tool reg\tg_account_store\config.py
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _parse_admin_ids(raw: str) -> set[int]:
    ids: set[int] = set()
    for part in (raw or "").split(","):
        part = part.strip()
        if part.isdigit():
            ids.add(int(part))
    return ids


BOT_TOKEN: str = os.getenv("BOT_TOKEN", "").strip()

_railway_domain = os.getenv("RAILWAY_PUBLIC_DOMAIN", "").strip()
_default_webapp = f"https://{_railway_domain}" if _railway_domain else "http://127.0.0.1:8080"
WEBAPP_URL: str = (os.getenv("WEBAPP_URL", "").strip() or _default_webapp).rstrip("/")

ADMIN_IDS: set[int] = _parse_admin_ids(os.getenv("ADMIN_IDS", "100001,9005923751"))

HOST: str = os.getenv("HOST", "0.0.0.0").strip()
PORT: int = int(os.getenv("PORT", "8080"))

_raw_db = os.getenv("DB_PATH", "store.db").strip()
_data_dir = os.getenv("DATA_DIR", "").strip()
if _data_dir:
    _data_path = Path(_data_dir)
    _data_path.mkdir(parents=True, exist_ok=True)
    DB_PATH: Path = _data_path / Path(_raw_db).name
    UPLOAD_DIR: Path = _data_path / "uploads"
else:
    DB_PATH = Path(_raw_db) if Path(_raw_db).is_absolute() else (BASE_DIR / _raw_db)
    UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

STORE_NAME: str = os.getenv("STORE_NAME", "KH Digital Store")
CURRENCY: str = os.getenv("CURRENCY", "$")
SUPPORT_USERNAME: str = os.getenv("SUPPORT_USERNAME", "@support")

PAYMENT_METHODS = [
    {
        "id": "aba",
        "name": "ABA Bank / KHQR",
        "account_name": os.getenv("PAYMENT_ABA_NAME", "SINA DIGITAL"),
        "account_number": os.getenv("PAYMENT_ABA_NUMBER", "000 123 456"),
        "note_kh": "ផ្ទេរប្រាក់តាម ABA ឬ KHQR រួចបញ្ចូលលេខយោង (Ref)",
        "note_en": "Transfer via ABA/KHQR and enter transaction reference",
        "badge": "INSTANT",
    },
    {
        "id": "wing",
        "name": "Wing Bank",
        "account_name": os.getenv("PAYMENT_ABA_NAME", "SINA DIGITAL"),
        "account_number": os.getenv("PAYMENT_WING_NUMBER", "012 345 678"),
        "note_kh": "ផ្ទេរប្រាក់តាម Wing រួចផ្ញើលេខប្រតិបត្តិការ",
        "note_en": "Transfer via Wing and submit transaction ID",
        "badge": "FAST",
    },
    {
        "id": "usdt",
        "name": "USDT (TRC20)",
        "account_name": "TRC20 Network",
        "account_number": os.getenv("PAYMENT_USDT_TRC20", "TExampleTRC20WalletAddressHere123456"),
        "note_kh": "ផ្ញើ USDT តាមបណ្ដាញ TRC20 តែប៉ុណ្ណោះ",
        "note_en": "Send USDT via TRC20 network only",
        "badge": "CRYPTO",
    },
]

DEV_MODE: bool = os.getenv("DEV_MODE", "true").lower() in ("1", "true", "yes", "on")
