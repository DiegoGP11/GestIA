# GestIA

Sistema web de gestión de inventario y ventas para bodegas y minimarkets, con un asistente de consultas en lenguaje natural basado en un agente con tool calling (Text-to-SQL y pronóstico de ventas).

**Pretesis:** Big Data y Ciencia de Datos. 
**Autores:** Diego Sair Guizado Prado, Gabriel Vidal Fanola Cardenas 
**Asesor:** Raúl López Amesquita

## Estado del avance

- [x] Modelo de datos relacional (3FN) en PostgreSQL (Supabase)
- [x] Carga de datos desde Excel con validación y reporte de errores (herramienta del propietario)
- [x] Datos de prueba cargados (60 productos, 665 ventas)
- [x] Backend base (FastAPI)
- [x] Web básica (landing y panel)
- [ ] Indicadores (consultas SQL diseñadas): stock bajo, por vencer, ventas por periodo, más vendidos, rotación
- [ ] Registro de entradas, salidas y ventas desde la web
- [ ] Login con Supabase Auth, rol de propietario y aislamiento de datos por negocio (RLS)
- [ ] Agente de consultas con tool calling (API de Claude) y herramienta Text-to-SQL de solo lectura
- [ ] Módulo predictivo: competencia de modelos (regresión, Random Forest, XGBoost), PKL y pronóstico del mes siguiente
- [ ] Benchmark del asistente
- [ ] Pruebas con bodegas reales y encuesta SUS

## Arquitectura

```
Usuario (web HTML, CSS y JS) --> API FastAPI --> Supabase (PostgreSQL)
                                     |
                         Agente con tool calling (Claude)
                           |- Text-to-SQL (solo lectura)
                           |- Pronóstico (modelo guardado en PKL)
```

No se usa RAG: los datos del negocio son estructurados y se consultan directamente con SQL.

## Tecnologías

| Capa | Herramienta |
|---|---|
| Base de datos | PostgreSQL (Supabase) |
| Autenticación | Supabase Auth |
| Backend | Python, FastAPI, psycopg, pandas |
| Frontend | HTML, CSS y JavaScript |
| Asistente | API de Claude (tool calling) |
| Pronóstico | scikit-learn, XGBoost; modelo guardado en PKL |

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
2. Agrega las unidades de medida (und, kg, l, caja, paq, bot, frasco) en la tabla `unidades_medida`.
3. Crea el archivo `backend/.env` con tu conexión (Session pooler). Este archivo no se sube al repositorio:
   ```
   DATABASE_URL=postgresql://usuario:clave@host:5432/postgres
   ```
4. Instala dependencias:
   ```
   cd backend
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
5. Carga inicial de datos de un negocio:
   ```
   python -m app.ingesta.cargar_excel "ruta\al\archivo.xlsx"
   ```

## Plantilla de Excel

Cuatro hojas: `productos`, `compras`, `ventas` y `ajustes`. La carga la realiza el propietario de la plataforma. Si una fila tiene errores no se inserta nada y se genera `errores_carga.csv` con la hoja, fila y campo.

## Notas

Los datos incluidos son de prueba. No se suben claves ni datos reales de negocios.
