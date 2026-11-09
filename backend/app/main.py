from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.db import pool


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool.open()
    yield
    pool.close()


app = FastAPI(title="GestIA", lifespan=lifespan)


@app.get("/salud")
def salud():
    with pool.connection() as conn:
        n = conn.execute("select count(*) as n from negocios").fetchone()["n"]
    return {"estado": "ok", "negocios": n}