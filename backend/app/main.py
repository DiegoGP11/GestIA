from contextlib import asynccontextmanager

import httpx
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel
from app.routers import inventario, productos, ventas

from app.auth import SUPABASE_KEY, SUPABASE_URL, usuario_actual
from app.db import pool
from app.routers import productos, ventas


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool.open()
    yield
    pool.close()


app = FastAPI(title="GestIA", lifespan=lifespan)
app.include_router(productos.router)
app.include_router(inventario.router)
app.include_router(ventas.router)


class Credenciales(BaseModel):
    email: str
    password: str


@app.get("/salud")
def salud():
    with pool.connection() as conn:
        n = conn.execute("select count(*) as n from negocios").fetchone()["n"]
    return {"estado": "ok", "negocios": n}


@app.post("/login")
def login(c: Credenciales):
    r = httpx.post(
        f"{SUPABASE_URL}/auth/v1/token?grant_type=password",
        headers={"apikey": SUPABASE_KEY},
        json={"email": c.email, "password": c.password},
        timeout=10,
    )
    if r.status_code != 200:
        raise HTTPException(401, "Correo o clave incorrectos")
    return {"access_token": r.json()["access_token"]}


@app.get("/yo")
def yo(u: dict = Depends(usuario_actual)):
    return u