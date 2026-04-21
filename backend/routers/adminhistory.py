from fastapi import APIRouter, Depends, HTTPException, Query
from backend.database import get_db

router = APIRouter(prefix="/adminhistory", tags=["Adminhistory"])

@router.get("/history")
def get_history(db=Depends(get_db)):
    cur = db.cursor()

    cur.execute("""
        SELECT
            h.history_id,
            m.mat_code,
            m.mat_name,
            mt.mat_type_name,
            h.action_type,
            h.quantity,
            h.balance_after,
            h.created_at
        FROM material_history h
        JOIN sams_material m ON m.mat_id = h.mat_id
        JOIN material_type mt ON mt.mat_type_id = m.mat_type_id
        ORDER BY h.created_at DESC
    """)

    rows = cur.fetchall()

    return [
        {
            "history_id": r[0],
            "mat_code": r[1],
            "mat_name": r[2],
            "mat_type_name": r[3],
            "action_type": r[4],
            "quantity": float(r[5]),
            "balance_after": float(r[6]),
            "created_at": r[7]
        }
        for r in rows
    ]
