# Finanzas — Streamlit + Flask + SQLModel

Una app ligera para llevar tus **finanzas personales** con una **UI en Streamlit** y una **API en Flask**.  
Permite registrar **ingresos/gastos**, administrar **tarjetas de crédito** (pagos completos o **a meses**), ver **reportes** y progresos de pago. Pensada para correr localmente con **uv** o con **Docker Compose**.

---

## ✨ Características

- **UI (Streamlit)**
  - Dashboard con métricas y gráficas.
  - Alta y listado de movimientos.
  - **Tarjetas de crédito**: compras “full” o **MSI**, calendario de mensualidades, pagos, resumen con **barras de progreso** (total y del mes).

- **API (Flask + SQLModel)**
  - Endpoints para cuentas, categorías y transacciones.
  - Módulo de tarjetas (`cards`, `charges`, `installments`, `payments`) con **asignación FIFO** de pagos a mensualidades.
  - Auth simple por **Bearer token**.

- **DB**: SQLite por defecto (fácil de portar a Postgres si en algún momento lo deseas).
- **Gestor de dependencias**: [`uv`](https://docs.astral.sh/uv/).
- **Contenedores**: Docker / Docker Compose listos.

---

## 🧱 Arquitectura

```
finanzas/
├─ api/                 # Flask API (api.main:app)
├─ app/                 # Config, DB, modelos, semillas, lógica
├─ ui/                  # Streamlit (Home + pages/)
├─ pyproject.toml       # dependencias gestionadas por uv
├─ Dockerfile           # imagen base para API y UI
├─ docker-compose.yml   # orquesta API + UI
└─ .env                 # variables locales (no commitear)
```

---

## 🧩 Stack

- **UI**: Streamlit, Plotly, Pandas  
- **API**: Flask (+ Waitress para producción), Flask-CORS  
- **ORM**: SQLModel (sobre SQLAlchemy)  
- **DB**: SQLite (URL `sqlite:///...`)  
- **Gestor de paquetes**: `uv`  
- **Contenedores**: Docker / Docker Compose

---

## 🔐 Variables de entorno

Crea un archivo **`.env`** en la raíz:

```env
# Token compartido entre UI y API
API_TOKEN=mi-token-ultra-secreto

# API para que la UI sepa a dónde llamar
API_BASE_URL=http://127.0.0.1:5000

# DB local (SQLite). Puedes cambiarlo más adelante si migras.
DATABASE_URL=sqlite:///./finanzas.db
```

> La UI y la API leen **el mismo `.env`** en local.

---

## ▶️ Ejecutar con `uv` (sin Docker)

### 0) Requisitos
- Python 3.12+  
- [`uv`](https://docs.astral.sh/uv/) instalado

### 1) Instalar dependencias
```bash
uv venv                 # crea .venv local (opcional; uv lo maneja)
uv sync                 # instala dependencias según pyproject.toml / uv.lock
```

### 2) Sembrar datos base (cuentas/categorías)
```bash
uv run python -m app.seed
```

### 3) Levantar API y UI (dos terminales)

**Terminal 1 — API**
```bash
uv run python -m api.main
# producción opcional: uv run waitress-serve --listen=0.0.0.0:5000 api.main:app
```

**Terminal 2 — UI**
```bash
# desde la raíz del repo
uv run streamlit run ui/Home.py
# si hay problemas de import: PYTHONPATH=$(pwd) uv run streamlit run ui/Home.py
```

### 4) Abrir
- UI: http://localhost:8501  
- API health: http://127.0.0.1:5000/health

---

## 🐳 Ejecutar con **Docker Compose**

> Requiere **Docker Desktop** (Mac/Windows) o Docker Engine (Linux).

### 1) Archivos incluidos
- `Dockerfile`
- `.dockerignore`
- `docker-compose.yml`

### 2) Levantar
```bash
docker compose up -d --build
```

### 3) Sembrar datos
```bash
docker compose exec api uv run python -m app.seed
```

### 4) Abrir
- UI: http://localhost:8501  
- API: http://localhost:5000/health

### 5) Cerrar
```bash
docker compose down
```

---

## 🔌 Endpoints principales (API)

**Auth:** header `Authorization: Bearer <API_TOKEN>`

- `GET /health` → `{"ok": true}`

### Transacciones
- `GET /transactions?start=YYYY-MM-DD&end=YYYY-MM-DD&account_id=&category_id=`  
- `POST /transactions` → `{date, amount, description, account_id, category_id}`  
- `DELETE /transactions/<id>`

### Tarjetas de crédito
- `GET /cards` — listar  
- `POST /cards` → `{name, bank?, credit_limit?, cut_day, payment_day}`  
- `DELETE /cards/<id>` — elimina tarjeta + compras + mensualidades + pagos  
- `POST /cards/<card_id>/charges` → `{purchase_date, description, total_amount, mode: full|installments, months}`  
- `POST /cards/<card_id>/payments` → `{payment_date, amount, notes?}`  
- `GET /cards/<card_id>/summary` — resumen con **FIFO**:
  ```json
  {
    "raw_total": 0,
    "payments_total": 0,
    "paid_allocated": 0,
    "balance": 0,
    "due_this_month_total": 0,
    "due_this_month_remaining": 0,
    "utilization": 0.42,
    "upcoming": [{ "line_id": 1, "due_date": "YYYY-MM-DD", "amount": 500, "remaining_amount": 200 }]
  }
  ```
- `POST /installments/<line_id>/mark_paid` (opcional, marca mensualidad como pagada)
