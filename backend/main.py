from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.models.users import router as users_router
from backend.login.auth import router as auth_router
from backend.models.material_type import router as material_type_router
from backend.models.branch import router as branch_router
from backend.models.material import router as material_router
from backend.routers.requests import router as requests_router
from backend.routers.adminrequests import router as adminrequests_router
from backend.routers.adminstock import router as adminstock_router
from backend.routers.adminhistory import router as adminhistory_router
from backend.routers.approvals import router as approvals_router
# from backend.routers.reset_password import router as reset_password_router

app = FastAPI(title="SAMS Backend")


# เพิ่มส่วนนี้เพื่อให้ Frontend (React/Vite) เชื่อมต่อได้
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {"message": "SAMS API is running"}

app.include_router(users_router)
app.include_router(auth_router)
app.include_router(material_type_router)
app.include_router(branch_router)
app.include_router(material_router)
app.include_router(requests_router)
app.include_router(adminrequests_router)
app.include_router(adminstock_router)
app.include_router(adminhistory_router)