from fastapi import APIRouter, Depends, HTTPException, status
from backend.database import get_db
from .auth_utils import verify_password
from pydantic import BaseModel

router = APIRouter(prefix="/auth", tags=["Auth"])

class LoginRequest(BaseModel):
    emp_code: str
    password: str

@router.post("/login")
def login(data: LoginRequest, db=Depends(get_db)):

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
        WHERE emp_code = %s
    """, (data.emp_code,))

    user = cur.fetchone()
    cur.close()

    # ---------- check user ----------
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="รหัสพนักงานหรือรหัสผ่านไม่ถูกต้อง"
        )

    # ---------- demo password ----------
    if data.password != "1234":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="รหัสพนักงานหรือรหัสผ่านไม่ถูกต้อง"
        )

    role = user[8]

    # ---------- validate role ----------
    if role not in ["Admin", "User"]:
        raise HTTPException(
            status_code=500,
            detail="Role ไม่ถูกต้องในระบบ"
        )

    # ---------- response ----------
    return {
        "status": "success",
        "user": {
            "user_id": user[0],
            "emp_code": user[1],
            "full_name": user[2],
            "position": user[3],
            "branch_id": user[4],
            "service_point_id": user[5],
            "phone": user[6],
            "email": user[7],
            "role": role,
            "profile_image": user[9]
        }
    }





    