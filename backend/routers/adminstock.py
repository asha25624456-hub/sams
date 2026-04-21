from fastapi import APIRouter, Depends, HTTPException, Query
from backend.database import get_db

router = APIRouter(prefix="/adminstock", tags=["Adminstock"])

@router.get("/stock/overview")
def admin_stock_overview(db=Depends(get_db)):
    cur = db.cursor()

    try:
        sql = """
            SELECT
                m.mat_id,
                m.mat_code,
                m.mat_name,
                COALESCE(s.quantity, 0) AS stock_qty,
                COALESCE(r.reserved_qty, 0) AS reserved_qty,
                COALESCE(s.quantity, 0) - COALESCE(r.reserved_qty, 0) AS available_qty
            FROM sams_material m
            LEFT JOIN material_stock s 
                ON m.mat_id = s.mat_id
            LEFT JOIN (
                SELECT mat_id, SUM(quantity) AS reserved_qty
                FROM material_reserved
                GROUP BY mat_id
            ) r 
                ON m.mat_id = r.mat_id
            ORDER BY m.mat_name
        """

        cur.execute(sql)
        rows = cur.fetchall()

        return [
            {
                "mat_id": r[0],
                "mat_code": r[1],
                "mat_name": r[2],
                "stock_qty": r[3],
                "reserved_qty": r[4],
                "available_qty": r[5]
            }
            for r in rows
        ]

    finally:
        cur.close()


@router.get("/stock/low")
def admin_low_stock_alert(
    threshold: int = 10,
    db=Depends(get_db)
):
    cur = db.cursor()
    try:
        sql = """
            SELECT
                m.mat_id,
                m.mat_code,
                m.mat_name,
                COALESCE(s.quantity, 0) AS stock_qty,
                COALESCE(r.reserved_qty, 0) AS reserved_qty,
                COALESCE(s.quantity, 0) - COALESCE(r.reserved_qty, 0) AS available_qty
            FROM sams_material m
            LEFT JOIN material_stock s 
                ON m.mat_id = s.mat_id
            LEFT JOIN (
                SELECT mat_id, SUM(quantity) AS reserved_qty
                FROM material_reserved
                GROUP BY mat_id
            ) r 
                ON m.mat_id = r.mat_id
            WHERE (COALESCE(s.quantity,0) - COALESCE(r.reserved_qty,0)) <= %s
            ORDER BY available_qty ASC;
        """
        cur.execute(sql, (threshold,))
        rows = cur.fetchall()

        return [{
            "mat_id": r[0],
            "mat_code": r[1],
            "mat_name": r[2],
            "stock_qty": r[3],
            "reserved_qty": r[4],
            "available_qty": r[5]
        } for r in rows]

    finally:
        cur.close()


