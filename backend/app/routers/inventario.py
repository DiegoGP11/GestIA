from collections import defaultdict
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.auth import usuario_actual
from app.db import pool

router = APIRouter(prefix="/inventario", tags=["inventario"])


class ItemEntrada(BaseModel):
    producto_id: int
    cantidad: Decimal = Field(gt=0)
    costo_unitario: Decimal | None = Field(default=None, ge=0)


class EntradaNueva(BaseModel):
    motivo: str = "compra"
    items: list[ItemEntrada] = Field(min_length=1)


@router.post("/entradas", status_code=201)
def registrar_entrada(e: EntradaNueva, u: dict = Depends(usuario_actual)):
    ids = list({it.producto_id for it in e.items})
    with pool.connection() as conn:
        existentes = {
            r["id"]
            for r in conn.execute(
                "select id from productos where id = any(%s) and negocio_id = %s and activo",
                (ids, u["negocio_id"]),
            ).fetchall()
        }
        faltan = [i for i in ids if i not in existentes]
        if faltan:
            raise HTTPException(404, f"Productos no encontrados: {faltan}")

        mov_id = conn.execute(
            """
            insert into movimientos_inventario (negocio_id, tipo, motivo, user_id)
            values (%s, 'entrada', %s, %s) returning id
            """,
            (u["negocio_id"], e.motivo, u["user_id"]),
        ).fetchone()["id"]

        for it in e.items:
            conn.execute(
                """
                insert into detalle_movimiento (movimiento_id, producto_id, cantidad, costo_unitario)
                values (%s, %s, %s, %s)
                """,
                (mov_id, it.producto_id, it.cantidad, it.costo_unitario),
            )
    return {"movimiento_id": mov_id}


@router.get("/stock")
def stock(u: dict = Depends(usuario_actual)):
    with pool.connection() as conn:
        return conn.execute(
            """
            select producto_id, nombre, stock, stock_minimo,
                   stock <= stock_minimo as bajo_minimo
            from v_stock
            where negocio_id = %s
            order by nombre
            """,
            (u["negocio_id"],),
        ).fetchall()