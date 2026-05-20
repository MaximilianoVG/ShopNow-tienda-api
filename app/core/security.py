import jwt
from datetime import datetime, timedelta
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer

SECRET_KEY = "shopnow_secret"
ALGORITHM = "HS256"

security = HTTPBearer()

# Función para crear un token JWT
def crear_token(data: dict):
    data_copy = data.copy()
    data_copy["exp"] = datetime.utcnow() + timedelta(minutes=25)
    return jwt.encode(data_copy, SECRET_KEY, algorithm=ALGORITHM)
    # Función para validar un token JWT
def validar_token(credentials=Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except:
        raise HTTPException(status_code=401, detail="Token inválido")