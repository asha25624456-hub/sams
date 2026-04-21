from fastapi import APIRouter, Depends
from backend.database import get_db

router = APIRouter(
    prefix="/branches",
    tags=["Branches"]
)

@router.get("/")
def get_branches(db = Depends(get_db)):
    cur = db.cursor()
    cur.execute("""
        SELECT branch_id, branch_name
        FROM sams_branch
        ORDER BY branch_id
    """)
    rows = cur.fetchall()
    cur.close()

    return [
        {
            "branch_id": r[0],
            "branch_name": r[1]
        }
        for r in rows
    ]
