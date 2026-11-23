# GestIA

Sistema web de gestión de inventario y ventas para bodegas y minimarkets, con un asistente de consultas en lenguaje natural (Text-to-SQL + RAG).

**Pretesis:** Big Data y Ciencia de Datos. 
**Autores:** Diego Sair Guizado Prado, Gabriel Vidal Fanola Cardenas 
**Asesor:** Raúl López Amesquita

## Estado del avance

- [x] Modelo de datos relacional (3FN) en PostgreSQL (Supabase)
- [x] Carga de datos desde Excel con validación y reporte de errores
- [x] Datos de prueba cargados (60 productos, 665 ventas)
- [x] Backend base (FastAPI)
- [x] Web básica (landing y panel)
- [ ] Indicadores: stock bajo, por vencer, ventas por periodo, más vendidos
- [ ] Registro de entradas, salidas y ventas desde la web
- [ ] Asistente v1 (preguntas predefinidas)
- [ ] Asistente v2 (API de IA, RAG y Text-to-SQL) y benchmark
- [ ] Login y aislamiento de datos por negocio (RLS)
- [ ] Pruebas con bodegas reales y encuesta SUS

## Tecnologías

| Capa | Herramienta |
|---|---|
| Base de datos | PostgreSQL (Supabase) |
| Backend | Python, FastAPI, psycopg, pandas |
| Frontend | HTML, CSS y JavaScript |

## Estructura

```
gestia/
├─ backend/        API y carga de Excel (app/ingesta)
├─ frontend/       Web (landing y panel)
├─ db/             Esquema SQL y scripts
└─ docs/           Documentación
```

## Cómo ejecutarlo

1. Crea tu proyecto en Supabase y ejecuta `db/schema.sql` en el SQL Editor.
2. Copia `backend/.env.example` a `backend/.env` y pon tu `DATABASE_URL` (Session pooler).
3. Instala dependencias:
   ```
   cd backend
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
4. Carga los datos de prueba:
   ```
   python -m app.ingesta.cargar_excel "ruta\al\archivo.xlsx"
   ```

## Plantilla de Excel

Cuatro hojas: `productos`, `compras`, `ventas` y `ajustes`. Si una fila tiene errores no se inserta nada y se genera `errores_carga.csv` con la hoja, fila y campo.

## Notas

Los datos incluidos son de prueba. No se suben claves ni datos reales de negocios.