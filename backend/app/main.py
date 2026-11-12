from contextlib import asynccontextmanager
from pathlib import Path

import httpx
import psycopg
from fastapi import Depends, FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.auth import SUPABASE_KEY, SUPABASE_URL, usuario_actual
from app.db import pool
from app.routers import inventario, productos, ventas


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


class Registro(BaseModel):
    nombre_negocio: str = Field(min_length=2, max_length=80)
    email: str
    password: str = Field(min_length=6)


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


@app.post("/registro", status_code=201)
def registro(r: Registro):
    resp = httpx.post(
        f"{SUPABASE_URL}/auth/v1/signup",
        headers={"apikey": SUPABASE_KEY},
        json={"email": r.email, "password": r.password},
        timeout=15,
    )
    try:
        datos = resp.json()
    except ValueError:
        datos = {}
    if resp.status_code not in (200, 201):
        msg = datos.get("msg") or datos.get("error_description") or ""
        if "already" in msg.lower():
            raise HTTPException(400, "Ese correo ya está registrado")
        raise HTTPException(400, msg or "No se pudo crear la cuenta")
    user_id = (datos.get("user") or datos).get("id")
    if not user_id:
        raise HTTPException(400, "No se pudo crear la cuenta")
    try:
        with pool.connection() as conn:
            negocio_id = conn.execute(
                "insert into negocios (nombre) values (%s) returning id",
                (r.nombre_negocio.strip(),),
            ).fetchone()["id"]
            conn.execute(
                "insert into miembros (negocio_id, user_id, rol) values (%s, %s, 'dueno')",
                (negocio_id, user_id),
            )
    except psycopg.errors.ForeignKeyViolation:
        raise HTTPException(400, "No se pudo crear la cuenta. Revisa el correo e inténtalo de nuevo")
    return {"ok": True}


@app.get("/yo")
def yo(u: dict = Depends(usuario_actual)):
    with pool.connection() as conn:
        n = conn.execute("select nombre from negocios where id = %s", (u["negocio_id"],)).fetchone()
    return {**u, "negocio": n["nombre"] if n else None}


app.mount(
    "/",
    StaticFiles(directory=Path(__file__).resolve().parents[2] / "frontend", html=True),
    name="web",
)