from fastapi import APIRouter, Depends
from backend.database import get_db

router = APIRouter(prefix="/material-type", tags=["Material Type"])

@router.get("/")
def get_material_type(db = Depends(get_db)):
    cur = db.cursor()
    cur.execute("""
        SELECT mat_type_id, mat_type_name
        FROM material_type
        ORDER BY mat_type_id
    """)
    rows = cur.fetchall()
    cur.close()

    return [
        {
            "mat_type_id": r[0],
            "mat_type_name": r[1]
        }
        for r in rows
    ]
