# d:\tool reg\tg_account_store\app.py
import asyncio
import uuid
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import auth
import bot as tg_bot
import config
import database as db

WEBAPP_DIR = Path(__file__).resolve().parent / "webapp"

app = FastAPI(title=config.STORE_NAME, version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def _startup() -> None:
    db.init_db()


# ---------------------------------------------------------------------------
# Request Schemas
# ---------------------------------------------------------------------------

class PurchaseRequest(BaseModel):
    product_id: int
    quantity: int = Field(default=1, ge=1, le=50)


class TopupRequest(BaseModel):
    amount: float = Field(gt=0, le=10000)
    method: str = Field(min_length=1, max_length=64)
    reference_no: str = Field(min_length=1, max_length=128)
    receipt_url: str = ""
    note: str = ""


class CategoryCreate(BaseModel):
    name_kh: str = Field(min_length=1, max_length=80)
    name_en: str = Field(min_length=1, max_length=80)
    icon: str = "📦"
    sort_order: int = 0


class ProductUpsert(BaseModel):
    category_id: int
    name: str = Field(min_length=1, max_length=120)
    short_desc: str = ""
    description: str = ""
    price: float = Field(gt=0)
    old_price: float = 0.0
    warranty: str = "30 Days"
    badge: str = ""
    icon: str = "🔐"
    accent_color: str = "#6366f1"
    is_active: int = 1


class BulkStockRequest(BaseModel):
    product_id: int
    lines: str = Field(min_length=1)
    default_note: str = ""


class ReviewTopupRequest(BaseModel):
    admin_note: str = ""


class AdjustBalanceRequest(BaseModel):
    delta: float


# ---------------------------------------------------------------------------
# Public / User Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"ok": True, "store": config.STORE_NAME, "dev_mode": config.DEV_MODE}


@app.post("/api/auth/init")
def auth_init(tg_user: dict[str, Any] = Depends(auth.get_current_tg_user)) -> dict[str, Any]:
    user = db.upsert_user(tg_user)
    return {
        "user": user,
        "store": {
            "name": config.STORE_NAME,
            "currency": config.CURRENCY,
            "support": config.SUPPORT_USERNAME,
            "dev_mode": config.DEV_MODE,
        },
    }


@app.get("/api/store/bootstrap")
def store_bootstrap(tg_user: dict[str, Any] = Depends(auth.get_current_tg_user)) -> dict[str, Any]:
    user = db.upsert_user(tg_user)
    return {
        "user": user,
        "store": {
            "name": config.STORE_NAME,
            "currency": config.CURRENCY,
            "support": config.SUPPORT_USERNAME,
            "dev_mode": config.DEV_MODE,
        },
        "categories": db.list_categories(),
        "products": db.list_products(include_inactive=False),
        "payment_methods": config.PAYMENT_METHODS,
    }


@app.get("/api/products/{product_id}")
def get_product_detail(
    product_id: int,
    _tg_user: dict[str, Any] = Depends(auth.get_current_tg_user),
) -> dict[str, Any]:
    prod = db.get_product(product_id)
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found")
    return prod


@app.post("/api/orders/purchase")
async def purchase_product(
    req: PurchaseRequest,
    tg_user: dict[str, Any] = Depends(auth.get_current_tg_user),
) -> dict[str, Any]:
    db.upsert_user(tg_user)
    try:
        order = db.create_purchase(tg_user["tg_id"], req.product_id, req.quantity)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    asyncio.create_task(tg_bot.notify_order_delivered(tg_user["tg_id"], order))
    return order


@app.get("/api/orders/my")
def my_orders(tg_user: dict[str, Any] = Depends(auth.get_current_tg_user)) -> dict[str, Any]:
    return {"orders": db.list_user_orders(tg_user["tg_id"])}


@app.post("/api/uploads/receipt")
async def upload_receipt(
    file: UploadFile = File(...),
    _tg_user: dict[str, Any] = Depends(auth.get_current_tg_user),
) -> dict[str, str]:
    ext = Path(file.filename or "receipt.jpg").suffix.lower()
    if ext not in (".jpg", ".jpeg", ".png", ".webp"):
        raise HTTPException(status_code=400, detail="Only jpg, png, webp images allowed")
    data = await file.read()
    if len(data) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Image too large (max 5MB)")
    fname = f"{uuid.uuid4().hex}{ext}"
    out = config.UPLOAD_DIR / fname
    out.write_bytes(data)
    return {"url": f"/uploads/{fname}"}


@app.post("/api/topups")
async def submit_topup(
    req: TopupRequest,
    tg_user: dict[str, Any] = Depends(auth.get_current_tg_user),
) -> dict[str, Any]:
    user = db.upsert_user(tg_user)
    try:
        topup = db.create_topup(
            tg_id=tg_user["tg_id"],
            amount=req.amount,
            method=req.method,
            reference_no=req.reference_no,
            receipt_url=req.receipt_url,
            note=req.note,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    asyncio.create_task(tg_bot.notify_admin_new_topup(topup, user))
    return topup


@app.get("/api/topups/my")
def my_topups(tg_user: dict[str, Any] = Depends(auth.get_current_tg_user)) -> dict[str, Any]:
    return {"topups": db.list_user_topups(tg_user["tg_id"])}


# ---------------------------------------------------------------------------
# Admin Endpoints
# ---------------------------------------------------------------------------

def _admin_dep(tg_user: dict[str, Any] = Depends(auth.get_current_tg_user)) -> dict[str, Any]:
    return auth.require_admin(tg_user)


@app.get("/api/admin/dashboard")
def admin_dashboard(_admin: dict[str, Any] = Depends(_admin_dep)) -> dict[str, Any]:
    return {
        "stats": db.get_admin_dashboard(),
        "categories": db.list_categories(),
        "products": db.list_products(include_inactive=True),
        "topups": db.list_all_topups(),
        "orders": db.list_all_orders(),
        "users": db.list_all_users(),
    }


@app.post("/api/admin/categories")
def admin_create_category(
    req: CategoryCreate,
    _admin: dict[str, Any] = Depends(_admin_dep),
) -> dict[str, Any]:
    return db.create_category(req.name_kh, req.name_en, req.icon, req.sort_order)


@app.delete("/api/admin/categories/{category_id}")
def admin_delete_category(
    category_id: int,
    _admin: dict[str, Any] = Depends(_admin_dep),
) -> dict[str, bool]:
    db.delete_category(category_id)
    return {"ok": True}


@app.post("/api/admin/products")
def admin_create_product(
    req: ProductUpsert,
    _admin: dict[str, Any] = Depends(_admin_dep),
) -> dict[str, Any]:
    return db.create_product(req.model_dump())


@app.put("/api/admin/products/{product_id}")
def admin_update_product(
    product_id: int,
    req: ProductUpsert,
    _admin: dict[str, Any] = Depends(_admin_dep),
) -> dict[str, Any]:
    try:
        return db.update_product(product_id, req.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.delete("/api/admin/products/{product_id}")
def admin_delete_product(
    product_id: int,
    _admin: dict[str, Any] = Depends(_admin_dep),
) -> dict[str, bool]:
    db.delete_product(product_id)
    return {"ok": True}


@app.post("/api/admin/stock/bulk")
def admin_bulk_stock(
    req: BulkStockRequest,
    _admin: dict[str, Any] = Depends(_admin_dep),
) -> dict[str, Any]:
    try:
        added = db.bulk_add_stock(req.product_id, req.lines, req.default_note)
        return {"ok": True, "added": added}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/admin/stock/{product_id}")
def admin_list_stock(
    product_id: int,
    _admin: dict[str, Any] = Depends(_admin_dep),
) -> dict[str, Any]:
    return {"items": db.list_product_stock(product_id)}


@app.delete("/api/admin/stock/{stock_id}")
def admin_delete_stock(
    stock_id: int,
    _admin: dict[str, Any] = Depends(_admin_dep),
) -> dict[str, bool]:
    db.delete_stock_item(stock_id)
    return {"ok": True}


@app.post("/api/admin/topups/{topup_id}/approve")
async def admin_approve_topup(
    topup_id: int,
    req: ReviewTopupRequest,
    _admin: dict[str, Any] = Depends(_admin_dep),
) -> dict[str, Any]:
    try:
        res = db.review_topup(topup_id, approve=True, admin_note=req.admin_note)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    asyncio.create_task(tg_bot.notify_user_topup_status(res))
    return res


@app.post("/api/admin/topups/{topup_id}/reject")
async def admin_reject_topup(
    topup_id: int,
    req: ReviewTopupRequest,
    _admin: dict[str, Any] = Depends(_admin_dep),
) -> dict[str, Any]:
    try:
        res = db.review_topup(topup_id, approve=False, admin_note=req.admin_note)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    asyncio.create_task(tg_bot.notify_user_topup_status(res))
    return res


@app.post("/api/admin/users/{tg_id}/balance")
def admin_adjust_balance(
    tg_id: int,
    req: AdjustBalanceRequest,
    _admin: dict[str, Any] = Depends(_admin_dep),
) -> dict[str, Any]:
    try:
        return db.adjust_user_balance(tg_id, req.delta)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


# ---------------------------------------------------------------------------
# Static Files & WebApp Entry
# ---------------------------------------------------------------------------

app.mount("/uploads", StaticFiles(directory=str(config.UPLOAD_DIR)), name="uploads")
app.mount("/static", StaticFiles(directory=str(WEBAPP_DIR)), name="static")


@app.get("/")
def serve_index() -> FileResponse:
    return FileResponse(str(WEBAPP_DIR / "index.html"))
