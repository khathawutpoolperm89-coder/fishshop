"""FastAPI สำหรับร้านขายปลา (Vercel ใช้ตัวแปร app ในไฟล์นี้)"""
import base64
import hashlib
import hmac
import os
import time
import uuid
from typing import Literal

import httpx
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile
from pydantic import BaseModel, ConfigDict, Field

load_dotenv()

MAX_UPLOAD = 2 * 1024 * 1024  # Vercel จำกัดขนาด request จึงรับรูปไม่เกิน 2 MB
Category = Literal["น้ำจืด", "ทะเล", "สวยงาม"]
Status = Literal["new", "paid", "shipped", "cancelled"]


class ProductIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=80)
    category: Category
    price: int = Field(gt=0, le=1_000_000)  # บาท
    stock: int = Field(ge=0, le=100_000)
    description: str = Field(default="", max_length=500)
    image_url: str = Field(default="", max_length=3_000_000)


class OrderItem(BaseModel):
    product_id: int
    qty: int = Field(gt=0, le=100)


class OrderIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    customer_name: str = Field(min_length=1, max_length=80)
    phone: str = Field(pattern=r"^0\d{8,9}$")
    address: str = Field(min_length=10, max_length=300)
    items: list[OrderItem] = Field(min_length=1, max_length=30)


class Login(BaseModel):
    password: str = Field(max_length=200)


class StatusIn(BaseModel):
    status: Status


class StoreError(Exception):
    """ข้อผิดพลาดที่แสดงให้ผู้ใช้เห็นได้"""


class MemoryStore:
    """โหมดตัวอย่างในเครื่อง ข้อมูลหายเมื่อปิดเซิร์ฟเวอร์"""

    def __init__(self):
        seed = [
            ("ปลานิลสด", "น้ำจืด", 90, 40, "ตัวละประมาณ 600–800 กรัม"),
            ("ปลาทับทิม", "น้ำจืด", 130, 25, "เนื้อแน่น เหมาะกับนึ่งและเผา"),
            ("ปลากะพงขาว", "ทะเล", 220, 18, "ตัวละประมาณ 800 กรัม"),
            ("ปลาทูสด", "ทะเล", 80, 50, "ขายเป็นแพ็ก 500 กรัม"),
            ("ปลากัดฮาล์ฟมูน", "สวยงาม", 150, 12, "คละสี ตัวผู้"),
            ("ปลาทองออรันดา", "สวยงาม", 120, 15, "ขนาด 2–3 นิ้ว"),
        ]
        self.products = [
            dict(id=i, name=n, category=c, price=p, stock=s, description=d, image_url="")
            for i, (n, c, p, s, d) in enumerate(seed, 1)
        ]
        self.orders: list[dict] = []

    def list_products(self):
        return [p for p in self.products if p.get("active", True)]

    def _find(self, pid):
        for p in self.list_products():
            if p["id"] == pid:
                return p
        raise StoreError("ไม่พบสินค้า")

    def save_product(self, data, pid=None):
        if pid is None:
            row = {"id": max((p["id"] for p in self.products), default=0) + 1, **data}
            self.products.append(row)
            return row
        row = self._find(pid)
        row.update(data)
        return row

    def delete_product(self, pid):
        self._find(pid)["active"] = False

    def create_order(self, order):
        want: dict[int, int] = {}
        for item in order["items"]:
            want[item["product_id"]] = want.get(item["product_id"], 0) + item["qty"]
        rows = []
        for pid, qty in want.items():  # ตรวจให้ครบก่อนตัดสต็อก
            p = self._find(pid)
            if p["stock"] < qty:
                raise StoreError(f"{p['name']} เหลือ {p['stock']} รายการ")
            rows.append((p, qty))
        for p, qty in rows:
            p["stock"] -= qty
        new = {
            "id": len(self.orders) + 1,
            "customer_name": order["customer_name"],
            "phone": order["phone"],
            "address": order["address"],
            "status": "new",
            "total": sum(p["price"] * q for p, q in rows),
            "items": [dict(product_id=p["id"], name=p["name"], price=p["price"], qty=q) for p, q in rows],
        }
        self.orders.append(new)
        return new

    def list_orders(self):
        return list(reversed(self.orders))

    def set_status(self, oid, status):
        order = next((o for o in self.orders if o["id"] == oid), None)
        if not order:
            raise StoreError("ไม่พบคำสั่งซื้อ")
        if order["status"] == "cancelled":
            raise StoreError("คำสั่งซื้อนี้ยกเลิกแล้ว")
        if status == "cancelled":  # คืนสต็อก
            for item in order["items"]:
                for p in self.products:
                    if p["id"] == item["product_id"]:
                        p["stock"] += item["qty"]
        order["status"] = status
        return order

    def upload(self, data, content_type, ext):
        return f"data:{content_type};base64,{base64.b64encode(data).decode()}"


class SupabaseStore:
    """เรียก Supabase REST และ Storage ด้วย httpx (ใช้ service role key ฝั่งเซิร์ฟเวอร์เท่านั้น)"""

    def __init__(self, url, key):
        self.url = url.rstrip("/")
        headers = {"apikey": key}
        if key.startswith("eyJ"):  # คีย์แบบ JWT เดิมต้องส่ง Authorization ด้วย
            headers["Authorization"] = f"Bearer {key}"
        self.http = httpx.Client(base_url=self.url, headers=headers, timeout=10)

    def _call(self, method, path, **kw):
        res = self.http.request(method, path, **kw)
        if res.is_error:
            body = res.json() if "json" in res.headers.get("content-type", "") else {}
            if body.get("code") == "P0001":  # raise exception จากฟังก์ชัน SQL
                raise StoreError(body["message"])
            print("Supabase error", res.status_code, res.text)
            raise HTTPException(502, "ฐานข้อมูลมีปัญหา กรุณาลองใหม่")
        return res.json() if res.content else None

    def list_products(self):
        return self._call("GET", "/rest/v1/products", params={"active": "is.true", "order": "id"})

    def save_product(self, data, pid=None):
        ret = {"Prefer": "return=representation"}
        if pid is None:
            rows = self._call("POST", "/rest/v1/products", json=data, headers=ret)
        else:
            rows = self._call("PATCH", "/rest/v1/products", json=data, headers=ret,
                              params={"id": f"eq.{pid}", "active": "is.true"})
        if not rows:
            raise StoreError("ไม่พบสินค้า")
        return rows[0]

    def delete_product(self, pid):
        self.save_product({"active": False}, pid)

    def create_order(self, order):
        return self._call("POST", "/rest/v1/rpc/create_order", json={"p": order})

    def list_orders(self):
        return self._call("GET", "/rest/v1/orders", params={"order": "id.desc", "limit": 100})

    def set_status(self, oid, status):
        return self._call("POST", "/rest/v1/rpc/set_order_status", json={"p_id": oid, "p_status": status})

    def upload(self, data, content_type, ext):
        path = f"fish/{uuid.uuid4().hex}.{ext}"
        self._call("POST", f"/storage/v1/object/{path}", content=data, headers={"Content-Type": content_type})
        return f"{self.url}/storage/v1/object/public/{path}"


_store = None


def get_store():
    global _store
    if _store is None:
        url, key = os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_SERVICE_ROLE_KEY")
        if url and key:
            _store = SupabaseStore(url, key)
        elif os.getenv("VERCEL"):
            raise HTTPException(503, "ยังไม่ได้ตั้งค่า Supabase")
        else:
            _store = MemoryStore()
    return _store


def _secrets():
    password, secret = os.getenv("ADMIN_PASSWORD", ""), os.getenv("SECRET_KEY", "")
    if len(password) < 8 or len(secret) < 32:
        raise HTTPException(503, "ตั้ง ADMIN_PASSWORD (8 ตัวขึ้นไป) และ SECRET_KEY (32 ตัวขึ้นไป) ก่อน")
    return password, secret


def _sign(expires: str) -> str:
    password, secret = _secrets()
    return hmac.new(secret.encode(), f"{expires}:{password}".encode(), hashlib.sha256).hexdigest()


def require_admin(authorization: str = Header(default="")):
    expires, _, signature = authorization.removeprefix("Bearer ").partition(".")
    good = _sign(expires)
    if not (hmac.compare_digest(signature.encode(), good.encode()) and expires.isdigit()
            and int(expires) > time.time()):
        raise HTTPException(401, "กรุณาเข้าสู่ระบบร้านค้า")


def notify(order):
    """แจ้งเตือนร้านผ่าน webhook (ถ้าตั้ง NOTIFY_WEBHOOK_URL ไว้)"""
    url = os.getenv("NOTIFY_WEBHOOK_URL")
    if not url:
        return
    text = f"ออเดอร์ใหม่ #{order['id']} ยอด {order['total']} บาท"
    try:
        httpx.post(url, json={"content": text, "text": text}, timeout=3).raise_for_status()
    except httpx.HTTPError as error:
        print("แจ้งเตือนไม่สำเร็จ:", type(error).__name__)


app = FastAPI(title="Fish Shop API", docs_url="/api/docs", openapi_url="/api/openapi.json")


@app.exception_handler(StoreError)
def store_error(_, error: StoreError):
    from fastapi.responses import JSONResponse
    return JSONResponse({"detail": str(error)}, status_code=409)


@app.get("/api/products")
def products(store=Depends(get_store)):
    return store.list_products()


@app.post("/api/orders", status_code=201)
def create_order(order: OrderIn, store=Depends(get_store)):
    saved = store.create_order(order.model_dump())
    notify(saved)
    return {"id": saved["id"], "total": saved["total"]}


@app.post("/api/admin/login")
def login(body: Login):
    password, _ = _secrets()
    if not hmac.compare_digest(body.password.encode(), password.encode()):
        time.sleep(1)  # ชะลอการเดารหัส
        raise HTTPException(401, "รหัสผ่านไม่ถูกต้อง")
    expires = str(int(time.time()) + 8 * 3600)
    return {"token": f"{expires}.{_sign(expires)}"}


admin = [Depends(require_admin)]


@app.post("/api/admin/products", status_code=201, dependencies=admin)
def add_product(product: ProductIn, store=Depends(get_store)):
    return store.save_product(product.model_dump())


@app.put("/api/admin/products/{pid}", dependencies=admin)
def edit_product(pid: int, product: ProductIn, store=Depends(get_store)):
    return store.save_product(product.model_dump(), pid)


@app.delete("/api/admin/products/{pid}", status_code=204, dependencies=admin)
def remove_product(pid: int, store=Depends(get_store)):
    store.delete_product(pid)


@app.get("/api/admin/orders", dependencies=admin)
def orders(store=Depends(get_store)):
    return store.list_orders()


@app.put("/api/admin/orders/{oid}", dependencies=admin)
def update_order(oid: int, body: StatusIn, store=Depends(get_store)):
    return store.set_status(oid, body.status)


@app.post("/api/admin/upload", dependencies=admin)
def upload(file: UploadFile = File(...), store=Depends(get_store)):
    data = file.file.read(MAX_UPLOAD + 1)
    if len(data) > MAX_UPLOAD:
        raise HTTPException(413, "รูปต้องไม่เกิน 2 MB")
    # ตรวจจากเนื้อไฟล์จริง ไม่เชื่อชื่อไฟล์หรือ Content-Type
    if data.startswith(b"\xff\xd8\xff"):
        kind, ext = "image/jpeg", "jpg"
    elif data.startswith(b"\x89PNG\r\n\x1a\n"):
        kind, ext = "image/png", "png"
    elif data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        kind, ext = "image/webp", "webp"
    else:
        raise HTTPException(415, "รองรับเฉพาะ JPG, PNG, WEBP")
    return {"url": store.upload(data, kind, ext)}
