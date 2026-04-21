from fastapi import APIRouter, Depends, HTTPException, Query
from backend.database import get_db

router = APIRouter(prefix="/materials", tags=["Materials"])

# ---------------- CREATE ----------------
@router.post("/")
def create_material(data: dict, db=Depends(get_db)):

    cur = db.cursor()
    try:
        # 1️⃣ insert sams_material
        cur.execute("""
        INSERT INTO sams_material
            (
                mat_code,
                mat_name,
                mat_type_id,
                unit_pack,
                qty_per_pack,
                unit_sub,
                price_per_pack
            )
        VALUES (%s,%s,%s,%s,%s,%s,%s)
        RETURNING mat_id
        """, (
            data["mat_code"],
            data["mat_name"],
            data["mat_type_id"],
            data["unit_pack"],
            data["qty_per_pack"],
            data["unit_sub"],
            data["price_per_pack"]
        ))

        mat_id = cur.fetchone()[0]

        # 2️⃣ ดึง stock_qty แบบปลอดภัย
        stock_qty = data.get("stock_qty", 0)

        # 3️⃣ insert stock เฉพาะตอนมีของเข้า
        if stock_qty > 0:
            cur.execute("""
                INSERT INTO material_stock
                (mat_id, quantity, unit_price, import_date)
                VALUES (%s,%s,%s,NOW())
            """, (
                mat_id,
                stock_qty,
                data["price_per_pack"]
            ))

        db.commit()
        return {
            "message": "เพิ่มข้อมูลวัสดุสำเร็จ",
            "mat_id": mat_id
        }

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))

    finally:
        cur.close()


# ---------------- GET list (ทุกหน้าใช้เหมือนกัน) ----------------
@router.get("/list")
def list_materials(db=Depends(get_db)):
    cur = db.cursor()
    cur.execute("""
        SELECT
            mat_id,
            mat_code,
            mat_name,
            mat_type_id,
            mat_type_name,
            unit_sub,
            is_active,
            balance_qty,
            last_import
        FROM v_material_balance
        ORDER BY mat_code
    """)

    rows = cur.fetchall()

    return [{
        "mat_id": r[0],
        "mat_code": r[1],
        "mat_name": r[2],
        "mat_type_id": r[3],
        "mat_type_name": r[4],
        "unit_sub": r[5],
        "is_active": r[6],        
        "balance_qty": r[7],
        "last_import": r[8].isoformat() if r[8] else None
    } for r in rows]



# ---------------- DETAIL ----------------
@router.get("/{mat_id}")
def get_material_detail(mat_id: int, db=Depends(get_db)):
    cur = db.cursor()

    cur.execute("""
        SELECT
            m.mat_id,
            m.mat_code,
            m.mat_name,
            m.mat_type_id,
            mt.mat_type_name,
            m.unit_pack,
            m.qty_per_pack,
            m.unit_sub,
            m.price_per_pack,
            m.is_active,
            COALESCE(SUM(ms.quantity),0) AS balance_qty
        FROM sams_material m
        LEFT JOIN material_type mt ON mt.mat_type_id = m.mat_type_id
        LEFT JOIN material_stock ms ON ms.mat_id = m.mat_id
        WHERE m.mat_id = %s
        GROUP BY
            m.mat_id,
            mt.mat_type_name,
            m.unit_pack,
            m.qty_per_pack,
            m.unit_sub,
            m.price_per_pack,
            m.is_active
    """, (mat_id,))

    r = cur.fetchone()

    if not r:
        raise HTTPException(404, "ไม่พบวัสดุ")

    return {
        "mat_id": r[0],
        "mat_code": r[1],
        "mat_name": r[2],
        "mat_type_id": r[3],
        "mat_type_name": r[4],
        "unit_pack": r[5],
        "qty_per_pack": r[6],
        "unit_sub": r[7],
        "price_per_pack": r[8],
        "is_active": r[9],
        "balance_qty": r[10]
    }

# ---------------- UPDATE ----------------
@router.put("/{mat_id}")
def update_material(mat_id: int, data: dict, db=Depends(get_db)):

    cur = db.cursor()

    try:
        # check duplicate code
        cur.execute("""
            SELECT 1 FROM sams_material
            WHERE mat_code=%s AND mat_id<>%s
        """, (data["mat_code"], mat_id))
        if cur.fetchone():
            raise HTTPException(400, "รหัสวัสดุซ้ำ")

        # update
        cur.execute("""
            UPDATE sams_material
            SET
                mat_code=%s,
                mat_name=%s,
                mat_type_id=%s,
                unit_pack=%s,
                qty_per_pack=%s,
                unit_sub=%s,
                price_per_pack=%s
            WHERE mat_id=%s
        """, (
            data["mat_code"],
            data["mat_name"],
            data["mat_type_id"],
            data["unit_pack"],
            data["qty_per_pack"],
            data["unit_sub"],
            data["price_per_pack"],
            mat_id
        ))

        if cur.rowcount == 0:
            raise HTTPException(404, "ไม่พบวัสดุ")

        db.commit()
        return {
            "message": "เพิ่มข้อมูลวัสดุสำเร็จ",
            "mat_id": mat_id
        }


    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(400, str(e))
    finally:
        cur.close()


# ---------------- DELETE ----------------
@router.delete("/{mat_id}")
def delete_material(mat_id: int, db=Depends(get_db)):
    cur = db.cursor()
    try:
        cur.execute("""
            UPDATE sams_material
            SET is_active = false
            WHERE mat_id = %s
        """, (mat_id,))

        if cur.rowcount == 0:
            raise HTTPException(404, "ไม่พบวัสดุ")

        db.commit()
        return {"message": "ปิดการใช้งานวัสดุแล้ว"}

    except Exception as e:
        db.rollback()
        raise HTTPException(500, str(e))
    finally:
        cur.close()


# ---------------- Admin IN (เพิ่ม stock) ----------------
@router.post("/{mat_id}/stock")
def add_stock(mat_id: int, data: dict, db=Depends(get_db)):
    cur = db.cursor()
    try:
        qty = data["quantity"]
        unit_price = data.get("unit_price", 0)

        # 1) update / insert stock
        cur.execute("SELECT quantity FROM material_stock WHERE mat_id = %s", (mat_id,))
        row = cur.fetchone()

        if row:
            cur.execute("""
                UPDATE material_stock
                SET 
                    quantity = quantity + %s,
                    unit_price = %s,
                    import_date = NOW()
                WHERE mat_id = %s
            """, (qty, unit_price, mat_id))
        else:
            cur.execute("""
                INSERT INTO material_stock
                    (mat_id, quantity, unit_price, import_date)
                VALUES (%s, %s, %s, NOW())
            """, (mat_id, qty, unit_price))

        # 2) คำนวณ balance หลังเพิ่ม
        cur.execute("""
            SELECT COALESCE(SUM(
                CASE 
                    WHEN action_type='IN'  THEN quantity
                    WHEN action_type='OUT' THEN -quantity
                END
            ),0)
            FROM material_history
            WHERE mat_id=%s
        """, (mat_id,))

        current_balance = cur.fetchone()[0]
        new_balance = current_balance + qty

        # 3) insert history (ให้ตรง schema)
        cur.execute("""
            INSERT INTO material_history
                (
                    mat_id,
                    action_type,
                    quantity,
                    balance_after,
                    ref_table,
                    ref_id,
                    created_at
                )
            VALUES (%s,'IN',%s,%s,'material_stock',%s,NOW())
        """, (mat_id, qty, new_balance, mat_id))

        db.commit()
        return {"message": "นำเข้าสินค้าเรียบร้อย"}

    except Exception as e:
        db.rollback()
        raise HTTPException(500, str(e))
    finally:
        cur.close()

