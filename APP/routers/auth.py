import os
from datetime import datetime, timedelta, timezone
from typing import Annotated
import jwt
from fastapi import APIRouter, Depends, HTTPException, status,Request
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from APP.database import get_db
from APP.modelos.usuarios import Usuario
from APP.hash import verify
from APP.limiter import limiter



router = APIRouter(prefix="/auth", tags=["Autenticación"])

CLAVE = os.getenv("CLAVE")
ALGORITMO = os.getenv("ALGORITMO", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30))
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

def crear_token(data: dict) -> str:
    if not CLAVE:
        raise RuntimeError("Falta definir CLAVE en el archivo .env")
    payload = data.copy()
    payload["exp"] = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode(payload, CLAVE, algorithm=ALGORITMO)

def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], db: Annotated[Session, Depends(get_db)]) -> Usuario:
    exception = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="No se pudieron validar las credenciales", headers={"WWW-Authenticate": "Bearer"})
    try:
        if not CLAVE:
            raise exception
        payload = jwt.decode(token, CLAVE, algorithms=[ALGORITMO])
        user_id = payload.get("sub")
        if user_id is None:
            raise exception
        usuario_id = int(user_id)
    except (jwt.PyJWTError, TypeError, ValueError):
        raise exception
    usuario = db.query(Usuario).filter(Usuario.usuario_id == usuario_id).first()
    if usuario is None:
        raise exception
    return usuario

@router.post("/login")
@limiter.limit("5/minute")
def login(request : Request, form: Annotated[OAuth2PasswordRequestForm, Depends()], db: Annotated[Session, Depends(get_db)]):
    usuario = db.query(Usuario).filter(Usuario.dni == form.username.strip()).first()
    if usuario is None or not verify(form.password, usuario.contraseña_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciales inválidas")
    return {"access_token": crear_token({"sub": str(usuario.usuario_id)}), "token_type": "bearer"}