from decimal import Decimal

import psycopg
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field


from app.auth import usuario_actual
from app.db import pool

router = APIRouter(prefix="/productos", tags=["productos"])


class ProductoNuevo(BaseModel):
    nombre: str
    precio_venta: Decimal = Field(ge=0)
    unidad: str = "und"
    codigo: str | None = None
    categoria: str | None = None
    precio_compra: Decimal | None = Field(default=None, ge=0)
    stock_minimo: Decimal = Field(default=0, ge=0)


@router.get("")
def listar(u: dict = Depends(usuario_actual)):
    with pool.connection() as conn:
        return conn.execute(
            """
            select p.id, p.codigo, p.nombre, c.nombre as categoria,
                   um.abreviatura as unidad, p.precio_compra, p.precio_venta,
                   p.stock_minimo, s.stock
            from productos p
            join v_stock s on s.producto_id = p.id
            join unidades_medida um on um.id = p.unidad_id
            left join categorias c on c.id = p.categoria_id
            where p.negocio_id = %s and p.activo
            order by p.nombre
            """,
            (u["negocio_id"],),
        ).fetchall()


@router.post("", status_code=201)
def crear(p: ProductoNuevo, u: dict = Depends(usuario_actual)):
    if u["rol"] != "dueno":
        raise HTTPException(403, "Solo el dueño puede crear productos")
    with pool.connection() as conn:
        unidad = conn.execute(
            "select id from unidades_medida where abreviatura = %s", (p.unidad,)
        ).fetchone()
        if not unidad:
            raise HTTPException(400, f"Unidad desconocida: {p.unidad}")
        categoria_id = None
        if p.categoria:
            categoria_id = conn.execute(
                """
                insert into categorias (negocio_id, nombre) values (%s, %s)
                on conflict (negocio_id, nombre) do update set nombre = excluded.nombre
                returning id
                """,
                (u["negocio_id"], p.categoria),
            ).fetchone()["id"]
        try:
            fila = conn.execute(
                """
                insert into productos (negocio_id, categoria_id, unidad_id, codigo,
                                       nombre, precio_compra, precio_venta, stock_minimo)
                values (%s, %s, %s, %s, %s, %s, %s, %s)
                returning id
                """,
                (u["negocio_id"], categoria_id, unidad["id"], p.codigo,
                 p.nombre, p.precio_compra, p.precio_venta, p.stock_minimo),
            ).fetchone()
        except psycopg.errors.UniqueViolation:
            raise HTTPException(409, "Ya existe un producto con ese código")
    return {"id": fila["id"]}