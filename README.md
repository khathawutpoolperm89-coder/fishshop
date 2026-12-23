# ตลาดปลาคุณน้ำ

Vue 3 + Vite 8 + FastAPI + Supabase + Vercel (ภูมิภาคโตเกียว `hnd1`)

## รันในเครื่อง
ต้องมี Node 22.12 ขึ้นไป และ Python 3.12 ขึ้นไป

```bash
npm install
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env             # เติม ADMIN_PASSWORD และ SECRET_KEY
npm run api                      # เทอร์มินัลที่ 1
npm run dev                      # เทอร์มินัลที่ 2 แล้วเปิด http://localhost:5173
```

ถ้าไม่ใส่ค่า Supabase จะใช้ข้อมูลตัวอย่างในหน่วยความจำ หน้าร้านค้าอยู่ที่ `/shop`

## ตรวจและเทสต์
```bash
npm run build   # vue-tsc แล้ว vite build
npm test        # unittest
```

## ขึ้นระบบจริง
1. **Supabase:** สร้างโปรเจกต์ (เลือกภูมิภาคโตเกียวให้ใกล้ API) แล้วรัน `supabase/schema.sql` ใน SQL Editor
2. **GitHub:**
   ```bash
   git init && git add . && git commit -m "first version"
   git branch -M main
   git remote add origin https://github.com/<ชื่อคุณ>/fishshop.git
   git push -u origin main
   ```
3. **Vercel:** Add New Project แล้วเลือก repo นี้ ใส่ Environment Variables ตาม `.env.example` (ต้องมี Supabase) แล้ว Deploy
   หลังจากนั้น push ขึ้น `main` จะ deploy อัตโนมัติ

`SUPABASE_SERVICE_ROLE_KEY` (หรือ secret key) เป็นค่าลับ ห้ามใส่ในโค้ดหน้าเว็บหรือ commit

## ยังไม่มีในเวอร์ชันนี้
- การชำระเงินออนไลน์ (ร้านติดต่อยืนยันเอง)
- การจำกัดจำนวนครั้งเรียก API: ก่อนเปิดใช้จริงควรตั้ง rate limit ใน Vercel Firewall โดยเฉพาะ `/api/admin/login` และ `/api/orders`
