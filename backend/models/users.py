from fastapi import APIRouter, Depends
from backend.database import get_db

router = APIRouter(prefix="/users", tags=["Users"])

# ✅ สำหรับหน้า Profile (ตัวเองเท่านั้น)
@router.get("/")
def get_user(emp_code: str , db = Depends(get_db)):
    cur = db.cursor()
    cur.execute("""
        SELECT user_id, emp_code, full_name, position, branch_id, service_point_id, phone, email, user_role, profile_image
        FROM sams_users
        WHERE emp_code = %s
    """, (emp_code,))
    r = cur.fetchone()
    cur.close()

    if not r:
        return {"message": "ไม่พบผู้ใช้"}

    return {
        "user_id": r[0],
        "emp_code": r[1],
        "full_name": r[2],
        "position": r[3],
        "branch_id": r[4],
        "service_point_id": r[5],
        "phone": r[6],
        "email": r[7],
        "user_role": r[8],
        "profile_image": r[9],
    }

# =========================
# ✅ Superadmin ดูผู้ใช้ทั้งหมด
# =========================
@router.get("/all")
def get_all_users(db=Depends(get_db)):
    cur = db.cursor()
    cur.execute("""
        SELECT 
            user_id,
            emp_code,
            full_name,
            position,
            branch_id,
            service_point_id,
            phone, 
            email, 
            user_role, 
            profile_image
        FROM sams_users
        ORDER BY user_id
    """)

    row = cur.fetchall()
    cur.close()

    users = []
    for u in row:
        users.append({
            "user_id": u[0],
            "emp_code": u[1],
            "full_name": u[2],
            "position": u[3],
            "branch_id": u[4],
            "service_point_id": u[5],
            "phone": u[6],
            "email": u[7],
            "user_role": u[8],
            "profile_image": u[9]
        })

    return users