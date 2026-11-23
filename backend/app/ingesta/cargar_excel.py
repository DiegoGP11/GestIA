"""Carga la plantilla estándar de GestIA (4 hojas) a PostgreSQL.

Uso:  python -m app.ingesta.cargar_excel ruta/archivo.xlsx
Variables en .env:  DATABASE_URL  y (opcional) NEGOCIO_ID
Todo ocurre en UNA transacción: si hay errores de validación no se inserta nada
y se escribe errores_carga.csv con el detalle por hoja, fila y campo.
"""
import os, sys
from collections import defaultdict

import pandas as pd
import psycopg
from dotenv import load_dotenv

load_dotenv()

COLS = {
    "productos": ["codigo", "nombre", "categoria", "unidad", "precio_compra", "precio_venta",
                  "stock_inicial", "stock_minimo", "fecha_vencimiento", "alias"],
    "compras":   ["fecha", "producto", "cantidad", "costo_unitario", "proveedor"],
    "ventas":    ["fecha", "nro_venta", "producto", "cantidad", "precio_unitario"],
    "ajustes":   ["fecha", "producto", "cantidad", "tipo", "motivo"],
}


def leer(path):
    hojas = pd.read_excel(path, sheet_name=None, dtype=str)
    errores = []
    for h, cols in COLS.items():
        if h not in hojas:
            errores.append((h, 0, "-", "Falta la hoja"))
            continue
        df = hojas[h]
        df.columns = [str(c).strip().lower() for c in df.columns]
        faltan = [c for c in cols if c not in df.columns]
        if faltan:
            errores.append((h, 0, ",".join(faltan), "Faltan columnas"))
        hojas[h] = df.apply(lambda s: s.str.strip() if s.dtype == object else s)
    return hojas, errores


def num(df, col, hoja, errores, obligatorio=True, minimo=None, estricto_pos=False):
    s = pd.to_numeric(df[col].str.replace(",", ".", regex=False), errors="coerce")
    for i in df.index[s.isna() & (df[col].notna() if not obligatorio else True)]:
        errores.append((hoja, i + 2, col, "No es un número" if pd.notna(df.at[i, col]) else "Vacío"))
    if estricto_pos:
        for i in s.index[s <= 0]:
            errores.append((hoja, i + 2, col, "Debe ser mayor que 0"))
    elif minimo is not None:
        for i in s.index[s < minimo]:
            errores.append((hoja, i + 2, col, f"Debe ser >= {minimo}"))
    return s


def fechas(df, col, hoja, errores, obligatorio=True):
    f = pd.to_datetime(df[col], errors="coerce", dayfirst=False)
    mal = f.isna() & (df[col].notna() if not obligatorio else True)
    for i in df.index[mal]:
        errores.append((hoja, i + 2, col, "Fecha inválida"))
    return f


def validar(h):
    e = []
    p, c, v, a = h["productos"].copy(), h["compras"].copy(), h["ventas"].copy(), h["ajustes"].copy()

    for i in p.index[p["nombre"].isna()]: e.append(("productos", i + 2, "nombre", "Vacío"))
    for i in p.index[p["unidad"].isna()]: e.append(("productos", i + 2, "unidad", "Vacío"))
    for i in p.index[p["codigo"].duplicated(keep=False) & p["codigo"].notna()]:
        e.append(("productos", i + 2, "codigo", "Código duplicado"))
    p["precio_compra_n"] = num(p, "precio_compra", "productos", e, obligatorio=False, minimo=0)
    p["precio_venta_n"] = num(p, "precio_venta", "productos", e, minimo=0)
    p["stock_inicial_n"] = num(p, "stock_inicial", "productos", e, minimo=0)
    p["stock_minimo_n"] = num(p, "stock_minimo", "productos", e, obligatorio=False, minimo=0)
    p["venc"] = fechas(p, "fecha_vencimiento", "productos", e, obligatorio=False)

    codigos = set(p["codigo"].dropna())
    for hoja, d in (("compras", c), ("ventas", v), ("ajustes", a)):
        d["fecha_n"] = fechas(d, "fecha", hoja, e)
        d["cant_n"] = num(d, "cantidad", hoja, e, estricto_pos=True)
        for i in d.index[~d["producto"].isin(codigos)]:
            e.append((hoja, i + 2, "producto", f"Producto no existe en el catálogo: {d.at[i, 'producto']}"))
    c["costo_n"] = num(c, "costo_unitario", "compras", e, obligatorio=False, minimo=0)
    v["precio_n"] = num(v, "precio_unitario", "ventas", e, obligatorio=False, minimo=0)
    for i in a.index[~a["tipo"].str.lower().isin(["entrada", "salida"])]:
        e.append(("ajustes", i + 2, "tipo", "Debe ser entrada o salida"))
    for i in v.index[v["nro_venta"].isna()]:
        e.append(("ventas", i + 2, "nro_venta", "Vacío"))
    return p, c, v, a, e


def cargar(path):
    hojas, errores = leer(path)
    if errores:
        return guardar_errores(errores)
    p, c, v, a, errores = validar(hojas)

    url = os.environ["DATABASE_URL"]
    with psycopg.connect(url, prepare_threshold=None) as conn:
        cur = conn.cursor()
        unidades = dict(cur.execute("select abreviatura, id from unidades_medida").fetchall())
        for i in p.index[~p["unidad"].isin(unidades)]:
            errores.append(("productos", i + 2, "unidad",
                            f"Unidad desconocida: {p.at[i, 'unidad']} (válidas: {', '.join(sorted(unidades))})"))
        if errores:
            return guardar_errores(errores)

        negocio_id = os.getenv("NEGOCIO_ID")
        if not negocio_id:
            negocio_id = str(cur.execute(
                "insert into negocios (nombre) values ('Bodega de prueba') returning id").fetchone()[0])
            print("Negocio creado:", negocio_id, "(guárdalo como NEGOCIO_ID en tu .env)")

        # categorías
        cats = {}
        for nombre in p["categoria"].dropna().unique():
            cats[nombre] = cur.execute(
                """insert into categorias (negocio_id, nombre) values (%s,%s)
                   on conflict (negocio_id, nombre) do update set nombre = excluded.nombre
                   returning id""", (negocio_id, nombre)).fetchone()[0]

        # productos y alias
        ids = {}
        for _, r in p.iterrows():
            pid = cur.execute(
                """insert into productos (negocio_id, categoria_id, unidad_id, codigo, nombre,
                       precio_compra, precio_venta, stock_minimo, fecha_vencimiento)
                   values (%s,%s,%s,%s,%s,%s,%s,%s,%s) returning id""",
                (negocio_id, cats.get(r["categoria"]), unidades[r["unidad"]], r["codigo"], r["nombre"],
                 None if pd.isna(r["precio_compra_n"]) else float(r["precio_compra_n"]),
                 float(r["precio_venta_n"]),
                 0 if pd.isna(r["stock_minimo_n"]) else float(r["stock_minimo_n"]),
                 None if pd.isna(r["venc"]) else r["venc"].date())).fetchone()[0]
            ids[r["codigo"]] = pid
            if pd.notna(r["alias"]):
                for al in {x.strip().lower() for x in r["alias"].split(";") if x.strip()}:
                    cur.execute("insert into productos_alias (producto_id, alias) values (%s,%s)", (pid, al))

        def movimiento(fecha, tipo, motivo, detalles):
            mid = cur.execute(
                "insert into movimientos_inventario (negocio_id, fecha, tipo, motivo) values (%s,%s,%s,%s) returning id",
                (negocio_id, fecha.to_pydatetime(), tipo, motivo)).fetchone()[0]
            cur.executemany(
                "insert into detalle_movimiento (movimiento_id, producto_id, cantidad, costo_unitario) values (%s,%s,%s,%s)",
                [(mid, ids[cod], q, costo) for cod, q, costo in detalles])
            return mid

        # stock inicial (un solo movimiento, un instante antes del primer dato)
        primera = min(c["fecha_n"].min(), v["fecha_n"].min(), a["fecha_n"].min()) - pd.Timedelta(minutes=1)
        movimiento(primera, "entrada", "stock inicial",
                   [(r["codigo"], float(r["stock_inicial_n"]),
                     None if pd.isna(r["precio_compra_n"]) else float(r["precio_compra_n"]))
                    for _, r in p.iterrows() if r["stock_inicial_n"] > 0])

        # compras: una entrada por (fecha, proveedor)
        for (f, prov), g in c.groupby(["fecha_n", c["proveedor"].fillna("sin proveedor")]):
            movimiento(f, "entrada", f"compra: {prov}",
                       [(r["producto"], float(r["cant_n"]), None if pd.isna(r["costo_n"]) else float(r["costo_n"]))
                        for _, r in g.iterrows()])

        # ventas: una salida + una venta por nro_venta
        precio_cat = p.set_index("codigo")["precio_venta_n"]
        for nro, g in v.groupby("nro_venta", sort=False):
            f = g["fecha_n"].iloc[0]
            lineas = [(r["producto"], float(r["cant_n"]),
                       float(precio_cat[r["producto"]] if pd.isna(r["precio_n"]) else r["precio_n"]))
                      for _, r in g.iterrows()]
            mid = movimiento(f, "salida", f"venta {nro}", [(cod, q, None) for cod, q, _ in lineas])
            vid = cur.execute(
                "insert into ventas (negocio_id, fecha, total, movimiento_id) values (%s,%s,%s,%s) returning id",
                (negocio_id, f.to_pydatetime(), round(sum(q * pu for _, q, pu in lineas), 2), mid)).fetchone()[0]
            cur.executemany(
                "insert into detalle_venta (venta_id, producto_id, cantidad, precio_unitario) values (%s,%s,%s,%s)",
                [(vid, ids[cod], q, pu) for cod, q, pu in lineas])

        # ajustes: un movimiento por fila
        for _, r in a.iterrows():
            movimiento(r["fecha_n"], r["tipo"].lower(), r["motivo"] if pd.notna(r["motivo"]) else "ajuste",
                       [(r["producto"], float(r["cant_n"]), None)])

        conn.commit()
        print(f"OK: {len(p)} productos, {c['fecha_n'].nunique()} fechas de compra, "
              f"{v['nro_venta'].nunique()} ventas, {len(a)} ajustes cargados.")


def guardar_errores(errores):
    df = pd.DataFrame(errores, columns=["hoja", "fila_excel", "campo", "error"])
    df.to_csv("errores_carga.csv", index=False, encoding="utf-8-sig")
    print(f"NO se cargó nada: {len(df)} errores. Revisa errores_carga.csv")
    print(df.head(15).to_string(index=False))


if __name__ == "__main__":
    cargar(sys.argv[1])