from fastapi import APIRouter, Depends, HTTPException, Query
from backend.database import get_db
from pydantic import BaseModel
from typing import List

router = APIRouter(prefix="/requests", tags=["Requests"])

class RequestItem(BaseModel):
    mat_id: int
    quantity: int

class CreateRequestPayload(BaseModel):
    items: List[RequestItem]

# ---------------- ใบเบิก ----------------
@router.post("/")
def create_request(
    payload: CreateRequestPayload,
    user_id: int = Query(..., description="ID ของผู้เบิก"),
    db=Depends(get_db)
):
    cur = db.cursor()

    try:
        items = payload.items

        if not items:
            raise HTTPException(400, "ต้องมีรายการวัสดุอย่างน้อย 1 รายการ")

        # ตรวจซ้ำ mat_id
        mat_ids = [i.mat_id for i in items]
        if len(mat_ids) != len(set(mat_ids)):
            raise HTTPException(400, "ห้ามเลือกวัสดุซ้ำในใบเบิกเดียวกัน")

        # ตรวจ qty > 0 + mat มีจริง
        for item in items:
            if item.quantity <= 0:
                raise HTTPException(400, "จำนวนเบิกต้องมากกว่า 0")

            cur.execute("SELECT mat_id FROM sams_material WHERE mat_id=%s", (item.mat_id,))
            if not cur.fetchone():
                raise HTTPException(400, f"ไม่พบวัสดุ ID {item.mat_id}")

        # 1) insert header
        cur.execute("""
            INSERT INTO material_req (user_id, req_status)
            VALUES (%s,'PENDING')
            RETURNING mat_req_id
        """, (user_id,))

        req_id = cur.fetchone()[0]

        # 2) insert details
        for item in items:
            cur.execute("""
                INSERT INTO material_req_detail
                    (mat_req_id, mat_id, req_qty, approve_qty)
                VALUES (%s,%s,%s,0)
            """, (
                req_id,
                item.mat_id,
                item.quantity
            ))

        db.commit()

        return {
            "message": "สร้างใบเบิกสำเร็จ",
            "request_id": req_id
        }

    except Exception as e:
        db.rollback()
        raise HTTPException(400, str(e))

    finally:
        cur.close()

# ---------------- ดูรายการวัสดุใบเบิก ----------------
@router.get("/mine")
def my_requests(user_id: int, db=Depends(get_db)):
    cur = db.cursor()

    cur.execute("""
                SELECT mat_req_id, req_status, req_date
                FROM material_req
                WHERE user_id=%s
                ORDER BY req_date DESC
            """, (user_id,))

    return cur.fetchall()

# ---------------- ดูรายละเอียดวัสดุใบเบิก ----------------
@router.get("/{req_id}")
def request_detail(req_id: int, db=Depends(get_db)):
    cur = db.cursor()

    cur.execute("""
            SELECT
                r.mat_req_id,
                r.req_status,
                r.req_date,
                m.mat_name,
                d.req_qty,
                d.approve_qty
            FROM material_req r
            JOIN material_req_detail d ON r.mat_req_id = d.mat_req_id
            JOIN sams_material m ON d.mat_id = m.mat_id
            WHERE r.mat_req_id=%s
        """, (req_id,))

    rows = cur.fetchall()   # ⭐ ดึงข้อมูลก่อน

    if not rows:
        raise HTTPException(404, "ไม่พบใบเบิกนี้")

    return [
        {
            "mat_req_id": r[0],
            "req_status": r[1],
            "req_date": r[2],
            "mat_name": r[3],
            "req_qty": r[4],
            "approve_qty": r[5]
        }
        for r in rows
    ]
