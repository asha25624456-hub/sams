from passlib.context import CryptContext
from auth_utils import get_password_hash

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

print(get_password_hash("1234"))

hashed = pwd_context.hash(password)

print(hashed)
