from collections import defaultdict
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.auth import usuario_actual
from app.db import pool

router = APIRouter(prefix="/ventas", tags=["ventas"])


class ItemVenta(BaseModel):
    producto_id: int
    cantidad: Decimal = Field(gt=0)


class VentaNueva(BaseModel):
    items: list[ItemVenta] = Field(min_length=1)


@router.post("", status_code=201)
def registrar(v: VentaNueva, u: dict = Depends(usuario_actual)):
    pedido: dict[int, Decimal] = defaultdict(Decimal)
    for it in v.items:
        pedido[it.producto_id] += it.cantidad
    ids = list(pedido)

    with pool.connection() as conn:
        filas = conn.execute(
            """
            select id, nombre, precio_compra, precio_venta
            from productos
            where id = any(%s) and negocio_id = %s and activo
            for update
            """,
            (ids, u["negocio_id"]),
        ).fetchall()
        prods = {p["id"]: p for p in filas}

        faltan = [i for i in ids if i not in prods]
        if faltan:
            raise HTTPException(404, f"Productos no encontrados: {faltan}")

        stock = {
            r["producto_id"]: r["stock"]
            for r in conn.execute(
                "select producto_id, stock from v_stock where producto_id = any(%s)",
                (ids,),
            ).fetchall()
        }
        for pid, cant in pedido.items():
            disponible = stock.get(pid, 0)
            if disponible < cant:
                raise HTTPException(
                    409,
                    f"Stock insuficiente de {prods[pid]['nombre']} (hay {disponible})",
                )

        mov_id = conn.execute(
            """
            insert into movimientos_inventario (negocio_id, tipo, motivo, user_id)
            values (%s, 'salida', 'venta', %s) returning id
            """,
            (u["negocio_id"], u["user_id"]),
        ).fetchone()["id"]

        total = sum(prods[pid]["precio_venta"] * cant for pid, cant in pedido.items())
        venta_id = conn.execute(
            """
            insert into ventas (negocio_id, total, movimiento_id)
            values (%s, %s, %s) returning id
            """,
            (u["negocio_id"], total, mov_id),
        ).fetchone()["id"]

        for pid, cant in pedido.items():
            p = prods[pid]
            conn.execute(
                """
                insert into detalle_venta (venta_id, producto_id, cantidad, precio_unitario)
                values (%s, %s, %s, %s)
                """,
                (venta_id, pid, cant, p["precio_venta"]),
            )
            conn.execute(
                """
                insert into detalle_movimiento (movimiento_id, producto_id, cantidad, costo_unitario)
                values (%s, %s, %s, %s)
                """,
                (mov_id, pid, cant, p["precio_compra"]),
            )

    return {"venta_id": venta_id, "total": total}