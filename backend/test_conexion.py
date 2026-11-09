import os
import psycopg
from dotenv import load_dotenv

load_dotenv()

with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
    with conn.cursor() as cur:
        cur.execute("""
            select n.nombre, count(p.id) as productos
            from negocios n
            left join productos p on p.negocio_id = n.id
            group by n.nombre
            order by 1
        """)
        for fila in cur.fetchall():
            print(fila)