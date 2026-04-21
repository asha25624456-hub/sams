from fastapi import APIRouter, Depends, HTTPException, Query
from backend.database import get_db

router = APIRouter(prefix="/adminrequests", tags=["Adminrequests"])

# ---------------- ใบเบิกรออนุมัติ  ----------------
@router.get("/pending")
def admin_pending_requests(db=Depends(get_db)):
    cur = db.cursor()

    try:
        cur.execute("""
            SELECT
                r.mat_req_id,
                r.mat_req_code,
                r.req_date,
                r.user_id,
                u.full_name,
                r.req_status,
                COUNT(d.detail_id) AS item_count,
                COALESCE(r.total_price, 0) AS total_price
            FROM material_req r
            JOIN sams_users u ON r.user_id = u.user_id
            LEFT JOIN material_req_detail d ON r.mat_req_id = d.mat_req_id
            WHERE r.req_status = 'PENDING'
            GROUP BY
                r.mat_req_id,
                r.mat_req_code,
                r.req_date,
                r.user_id,
                u.full_name,
                r.req_status,
                r.total_price
            ORDER BY r.req_date DESC
        """)

        rows = cur.fetchall()

        return [{
            "request_id": r[0],
            "request_code": r[1],
            "request_date": r[2],
            "user_id": r[3],
            "user_name": r[4],
            "status": r[5],
            "item_count": r[6],
            "total_price": float(r[7])
        } for r in rows]

    finally:
        cur.close()


# ---------------- detail ใบเบิกรออนุมัติ  ----------------
@router.get("/{req_id}")
def admin_request_detail(req_id: int, db=Depends(get_db)):
    cur = db.cursor()

    try:
        # -------- header --------
        cur.execute("""
            SELECT
                r.mat_req_id,
                r.mat_req_code,
                r.req_date,
                r.req_status,
                u.user_id,
                u.full_name,
                COALESCE(r.total_price,0)
            FROM material_req r
            JOIN sams_users u ON r.user_id = u.user_id
            WHERE r.mat_req_id=%s
        """, (req_id,))

        header = cur.fetchone()
        if not header:
            raise HTTPException(404, "ไม่พบใบเบิก")

        # -------- detail --------
        cur.execute("""
            SELECT
                m.mat_id,
                m.mat_code,
                m.mat_name,
                m.unit_sub,
                d.req_qty,
                COALESCE(v.available_qty,0) AS available_qty,
                CASE
                    WHEN COALESCE(v.available_qty,0) < d.req_qty THEN true
                    ELSE false
                END AS insufficient
            FROM material_req_detail d
            JOIN sams_material m ON d.mat_id = m.mat_id
            LEFT JOIN v_material_available v ON d.mat_id = v.mat_id
            WHERE d.mat_req_id=%s
            ORDER BY m.mat_name
        """, (req_id,))

        items = cur.fetchall()

        return {
            "header": {
                "request_id": header[0],
                "request_code": header[1],
                "request_date": header[2],
                "status": header[3],
                "user_id": header[4],
                "user_name": header[5],
                "total_price": float(header[6])
            },
            "items": [{
                "mat_id": r[0],
                "mat_code": r[1],
                "mat_name": r[2],
                "unit": r[3],
                "quantity": r[4],
                "available_qty": r[5],
                "insufficient": r[6]
            } for r in items]
        }

    finally:
        cur.close()


@router.get("/admin/history")
def admin_request_history(
    status: str = Query(None),   # optional filter
    db=Depends(get_db)
):
    cur = db.cursor()

    try:
        sql = """
            SELECT
                r.mat_req_id,
                r.mat_req_code,
                r.req_date,
                r.req_status,
                u.user_id,
                u.full_name,
                COUNT(d.detail_id) AS item_count,
                0 AS total_price
            FROM material_req r
            JOIN sams_users u ON r.user_id = u.user_id
            LEFT JOIN material_req_detail d ON r.mat_req_id = d.mat_req_id
        """

        params = []


        if status:
            sql += " WHERE r.req_status = %s"
            params.append(status)

        sql += """
            GROUP BY
                r.mat_req_id,
                r.mat_req_code,
                r.req_date,
                r.req_status,
                u.user_id,
                u.full_name
            ORDER BY r.req_date DESC
        """

        cur.execute(sql, params)
        rows = cur.fetchall()

        return [{
            "request_id": r[0],
            "request_code": r[1],
            "request_date": r[2],
            "status": r[3],
            "user_id": r[4],
            "user_name": r[5],
            "item_count": r[6],
            "total_price": float(r[7])
        } for r in rows]

    finally:
        cur.close()

# ---------------- approve อนุมัติ ----------------
@router.post("/{req_id}/approve")
def approve_request(req_id: int, db=Depends(get_db)):
    cur = db.cursor()

    try:
        # 1) lock ใบเบิก
        cur.execute("""
            SELECT mat_req_id
            FROM material_req
            WHERE mat_req_id=%s AND req_status='PENDING'
            FOR UPDATE
        """, (req_id,))

        if not cur.fetchone():
            raise HTTPException(400, "ใบเบิกไม่อยู่ในสถานะรออนุมัติ")

        # 2) ดึงรายการ
        cur.execute("""
            SELECT mat_id, req_qty
            FROM material_req_detail
            WHERE mat_req_id=%s
        """, (req_id,))
        items = cur.fetchall()

        if not items:
            raise HTTPException(400, "ไม่มีรายการวัสดุ")

        # 3) lock stock + ตรวจ
        for mat_id, qty in items:
            cur.execute("""
                SELECT quantity
                FROM material_stock
                WHERE mat_id=%s
                FOR UPDATE
            """, (mat_id,))

            row = cur.fetchone()
            if not row or row[0] < qty:
                raise HTTPException(400, f"วัสดุ {mat_id} คงเหลือไม่พอ")

        # 4) insert issue → trigger จะตัด stock
        for mat_id, qty in items:
            cur.execute("""
                INSERT INTO material_issue
                    (mat_req_id, mat_id, quantity, issue_date)
                VALUES (%s,%s,%s,NOW())
            """, (req_id, mat_id, qty))

        # 5) update approve_qty
        cur.execute("""
            UPDATE material_req_detail
            SET approve_qty=req_qty
            WHERE mat_req_id=%s
        """, (req_id,))

        # 6) update header status (กัน double approve)
        cur.execute("""
            UPDATE material_req
            SET req_status='APPROVED'
            WHERE mat_req_id=%s AND req_status='PENDING'
        """, (req_id,))

        if cur.rowcount == 0:
            raise HTTPException(409, "ใบเบิกถูกดำเนินการไปแล้ว")

        db.commit()
        return {"message": "อนุมัติและตัด stock เรียบร้อย"}

    except Exception as e:
        db.rollback()
        raise HTTPException(400, str(e))

    finally:
        cur.close()


# ---------------- Admin reject ปฏิเสธ ----------------
@router.post("/{req_id}/reject")
def reject_request(req_id: int, db=Depends(get_db)):
    cur = db.cursor()

    try:
        cur.execute("""
            UPDATE material_req
            SET req_status='REJECTED'
            WHERE mat_req_id=%s AND req_status='PENDING'
        """, (req_id,))

        db.commit()
        return {"message": "ปฏิเสธใบเบิกเรียบร้อย"}

    except Exception as e:
        db.rollback()
        raise HTTPException(400, str(e))

    finally:
        cur.close()
