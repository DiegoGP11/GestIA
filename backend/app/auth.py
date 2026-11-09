import os

import httpx
from dotenv import load_dotenv
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.db import pool

load_dotenv()

SUPABASE_URL = os.environ["SUPABASE_URL"].rstrip("/")
SUPABASE_KEY = os.environ["SUPABASE_KEY"]

bearer = HTTPBearer()


def usuario_actual(cred: HTTPAuthorizationCredentials = Depends(bearer)) -> dict:
    r = httpx.get(
        f"{SUPABASE_URL}/auth/v1/user",
        headers={"apikey": SUPABASE_KEY, "Authorization": f"Bearer {cred.credentials}"},
        timeout=10,
    )
    if r.status_code != 200:
        raise HTTPException(401, "Sesión inválida o vencida")
    user_id = r.json()["id"]
    with pool.connection() as conn:
        fila = conn.execute(
            "select negocio_id, rol from miembros where user_id = %s limit 1",
            (user_id,),
        ).fetchone()
    if not fila:
        raise HTTPException(403, "El usuario no pertenece a ninguna tienda")
    return {"user_id": user_id, "negocio_id": str(fila["negocio_id"]), "rol": fila["rol"]}