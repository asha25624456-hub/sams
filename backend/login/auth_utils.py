from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_password_hash(password) -> str:
    # บังคับให้เป็น str เท่านั้น
    password = str(password)
    return pwd_context.hash(password)

def verify_password(plain_password, hashed_password) -> bool:
    # บังคับให้เป็น str เท่านั้น
    plain_password = str(plain_password)
    hashed_password = str(hashed_password)
    return pwd_context.verify(plain_password, hashed_password)
  