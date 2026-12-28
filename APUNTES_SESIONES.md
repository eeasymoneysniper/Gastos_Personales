# 📒 Apuntes de aprendizaje — Sistema de Gestión de Gastos Personales

Notas de las **4 sesiones** de backend hechas en modo tutor sobre este proyecto.
La idea es que puedas repasar los conceptos, ver el porqué de cada cambio y tener los
patrones de código a mano.

---

## Índice

0. [Cómo está armado el proyecto](#0-cómo-está-armado-el-proyecto)
1. [Sesión 1 — Validación con Pydantic](#1-sesión-1--validación-con-pydantic)
2. [Sesión 2 — Errores y transacciones](#2-sesión-2--errores-y-transacciones)
3. [Sesión 3 — Paginación, orden y filtros](#3-sesión-3--paginación-orden-y-filtros)
4. [Sesión 4 — Dinero y base de datos](#4-sesión-4--dinero-y-base-de-datos)
5. [Chuleta de consulta rápida](#5-chuleta-de-consulta-rápida)
6. [Problemas típicos y su causa](#6-problemas-típicos-y-su-causa)
7. [Qué queda pendiente](#7-qué-queda-pendiente)

---

## 0. Cómo está armado el proyecto

**Stack:** FastAPI + SQLAlchemy + MySQL (driver `pymysql`) + JWT + Pydantic v2.
El frontend es un único `frontend/index.html` (HTML + JS) servido por FastAPI en `/app`.

### Estructura

```
APP/
├── main.py              # crea la app, registra routers, /health y monta /app
├── database.py          # engine, SessionLocal (sessionmaker) y get_db()
├── schemas.py           # validación de entrada/salida (Pydantic)
├── limiter.py           # slowapi: rate limit (login 5/min)
├── hash.py              # hash/verify de contraseñas (Argon2)
├── modelos/
│   ├── usuarios.py
│   ├── categoria.py     # UNIQUE(usuario_id, nombre) en la BD
│   └── gasto.py         # mo 
└── routers/
    ├── auth.py          # login, crear_token, get_current_user
    ├── usuarios.py      # registro, /usuarios/me
    ├── categorias.py    # CRUD categorías
    └── gastos.py        # CRUD gastos + paginación/filtros
frontend/index.html
```

### El recorrido de una petición

```
Cliente (docs / frontend)
   │  HTTP + JSON + token
   ▼
FastAPI
   ├─ valida params/body con Pydantic ──► si falla: 422 (no se ejecuta nada)
   ├─ ejecuta dependencias: get_db(), get_current_user()
   ▼
Endpoint (async def)
   ├─ consulta/modifica con SQLAlchemy
   ├─ db.commit()  ──► si falla: rollback() + HTTPException
   ▼
response_model (Pydantic)
   ├─ convierte el objeto ORM a JSON (necesita from_attributes=True)
   ▼
Respuesta HTTP al cliente
```

### Cómo levantar y probar

```bash
# servidor con recarga automática (desarrollo)
./venv/Scripts/uvicorn.exe APP.main:app --reload

# sin recarga (más limpio para apagar, sin el ruido de CancelledError)
./venv/Scripts/uvicorn.exe APP.main:app
```

- Documentación interactiva: `http://localhost:8000/docs`
- Frontend: `http://localhost:8000/app`
- Salud: `http://localhost:8000/health`

### Flujo de Git que usamos

```bash
git switch -c aprendizaje/<tema>      # rama por sesión/tema
# ... cambios y pruebas ...
git add <archivos>
git commit -m "Mensaje claro"
git switch main
git merge --no-ff aprendizaje/<tema>  # crea commit de merge (abre Vim: Esc → :wq → Enter)
git push
git branch -d aprendizaje/<tema>      # solo borra si ya está mergeada
```

> `--no-ff` deja registrado en el historial que hubo una rama y un merge.
> `-d` se niega a borrar una rama con commits sin integrar (protección).
> Si la borraste por error: `git reflog` muestra el hash y `git branch nombre <hash>` la recupera.

---

## 1. Sesión 1 — Validación con Pydantic

### 🎯 Idea central

**Pydantic valida lo que entra y lo que sale de la API.** Si algo no cumple, FastAPI
corta con **422** antes de ejecutar tu función (para la entrada) o falla la
serialización (para la salida).

### Los tres tipos de schema

| Schema | Para qué sirve | ¿Lleva restricciones? |
|---|---|---|
| `XCreate` | Contrato de **entrada** al crear | Sí (`Field(...)`) |
| `XUpdate` | Contrato de **entrada** para editar (campos opcionales) | Sí, pero permitiendo `None` |
| `XResponse` | Contrato de **salida** (qué se devuelve) | Solo tipos, **sin** restricciones |

Ejemplo real (`APP/schemas.py`):

```python
class GastoCreate(BaseModel):
    monto: Decimal = Field(ge=0, lt=100_000_000, max_digits=10,
                           decimal_places=2, allow_inf_nan=False)
    descripcion: str | None = Field(default=None, max_length=100)
    categoria_id: int = Field(ge=1)

class GastoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    gasto_id: int
    monto: Decimal
    descripcion: str | None = None
    fecha: datetime
    categoria_id: int
```

### Restricciones de `Field` que usamos

| Regla | Significado |
|---|---|
| `min_length`, `max_length` | Largo permitido de un string |
| `ge=1` | "greater or equal": valor ≥ 1 |
| `lt=100_000_000` | "less than": valor < 100.000.000 |
| `default=None` | Campo opcional |
| `max_digits=10`, `decimal_places=2` | Formato de un `Decimal` (se vio en Sesión 4) |
| `allow_inf_nan=False` | Rechaza `NaN` e `Infinity` |

### 422 vs 404: una diferencia clave

| Código | Qué significa | ¿Se ejecutó tu endpoint? | Forma de `detail` |
|---|---|---|---|
| **422** Unprocessable Entity | El JSON no cumple el schema (`ge=1`, `max_length`, etc.) | **No**, Pydantic corta antes | **Lista** de errores (`loc`, `msg`, `type`) |
| **404** Not Found | La petición era válida, pero el recurso no existe | **Sí**, tu código hizo `raise HTTPException(404, ...)` | **String** con el mensaje |

Pruebas que lo confirmaron:

- `descripcion` de 101 caracteres → **422** `"String should have at most 100 characters"`
- `categoria_id: 0` → **422** `"Input should be greater than or equal to 1"`
- `categoria_id: 999999` → **404** `"Categoría no encontrada"`

> Regla práctica: si el endpoint no se ejecutó, es 422; si se ejecutó y no encontró algo, es 404.

### `from_attributes=True` (en los `Response`)

SQLAlchemy te devuelve **objetos** (`Usuario`, `Categoria`, `Gasto`), no diccionarios.
`from_attributes=True` le dice a Pydantic:

> "No busques `objeto['nombre']`; buscá `objeto.nombre`."

- `UsuarioResponse`, `CategoriaResponse`, `GastoResponse` lo necesitan porque reciben objetos ORM.
- `Create`/`Update` **no** lo necesitan porque reciben JSON (que ya es un dict).

### Espacios y duplicados "invisibles" en categorías

**Problema encontrado:** se pudo crear `"Comida"` y `"Comida "` (con espacio final) como
categorías distintas.

**Por qué pasaba (dos causas juntas):**

1. Pydantic **no recorta espacios** por defecto; `"Comida "` tiene 7 caracteres y pasaba `max_length=100`.
2. La collation de MySQL es `utf8mb4_0900_ai_ci`:
   - `ai` = accent-insensitive, `ci` = **case-insensitive** → `Comida` y `comida` son iguales para el índice.
   - Es **NO PAD** → los espacios finales **sí** cuentan → `"Comida "` y `"Comida"` son distintas.

**Solución (normalizar en el borde, en el schema):**

```python
class CategoriaCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    nombre: str = Field(min_length=1, max_length=100)

class CategoriaUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    nombre: str | None = Field(default=None, min_length=1, max_length=100)
```

- `str_strip_whitespace=True` recorta espacios de todos los `str` del modelo **antes** de validar.
- ⚠️ **No** se pone en `UsuarioCreate`: ahí recortaría también la contraseña, y una contraseña con espacios es válida.

**¿Por qué en el schema y no con `.strip()` dentro de `crear_categoria`?**
Porque las categorías se crean y se renombran en endpoints distintos; si lo pones en el
schema, aplica a todos lados de una sola vez. Se normaliza **una vez, en el borde**.

### `UniqueConstraint` en el modelo

`APP/modelos/categoria.py` tenía una línea suelta `UniqueConstraint("usuario_id","nombre")`
que no hacía nada (no estaba en `__table_args__`). Se quitó. La unicidad real vive en la BD:

```sql
UNIQUE KEY `usuario_id` (`usuario_id`, `nombre`)
```

> Es un constraint **compuesto y por usuario**: cada usuario puede tener su propia "Comida".
> Pendiente para más adelante: declararlo bien en el modelo con `__table_args__` y usar migraciones (Alembic).

### ✅ Qué quedó en esta sesión

- `Field` con restricciones en todos los schemas de entrada.
- `categoria_id` obligatorio y ≥ 1 (en `GastoCreate`).
- `str_strip_whitespace=True` en `CategoriaCreate`/`CategoriaUpdate`.
- `GastoResponse.categoria_id` sin restricciones (es salida).
- Rama `aprendizaje/validacion` mergeada a `main`.

---

## 2. Sesión 2 — Errores y transacciones

### 🎯 Idea central

Pydantic valida el **formato**, pero no lo que pasa **cuando hablás con la base de datos**:
duplicados, claves foráneas, conexión caída. Si `db.commit()` falla y nadie lo captura,
FastAPI devuelve **500** y la sesión queda **inválida**.

### Qué pasa cuando falla un `commit()`

```
1. db.commit() falla → SQLAlchemy lanza IntegrityError / SQLAlchemyError
2. La transacción queda "pendiente de rollback" (sesión rota)
3. Cualquier consulta posterior en esa misma sesión → PendingRollbackError
4. Solución: db.rollback() para descartar los cambios y dejar la sesión sana
```

**Atomicidad (la A de ACID):** "o se aplica todo, o no se aplica nada".
El `rollback()` es el mecanismo que garantiza eso cuando algo falla.

### El patrón correcto

```python
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

@router.post("/categorias", response_model=CategoriaResponse,
             status_code=status.HTTP_201_CREATED)
async def crear_categoria(categoria: CategoriaCreate, db: ..., current_user: ...):
    nueva_categoria = Categoria(nombre=categoria.nombre, usuario_id=current_user.usuario_id)

    try:
        db.add(nueva_categoria)
        db.commit()
        db.refresh(nueva_categoria)
    except IntegrityError:                 # ← específico PRIMERO
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                            detail="Ya existe una categoria con ese nombre")
    except SQLAlchemyError:                # ← genérico DESPUÉS
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="Error al crear la categoria")

    return nueva_categoria                 # ← el return va DESPUÉS del try/except
```

### Los 3 errores típicos de este patrón (¡los vivimos!)

1. **Orden invertido de los `except`**: `IntegrityError` **hereda de** `SQLAlchemyError`.
   Python evalúa de arriba hacia abajo y gana el primero que coincide. Si ponías el genérico
   primero, se comía el duplicado y devolvía 500 en vez de 409.
   → **El más específico (hijo) siempre va antes que el genérico (padre).**

2. **Olvidarse el `return`**: si sacás `return nueva_categoria`, la función devuelve `None`
   y FastAPI falla validando la respuesta contra `response_model` → 500. No podés crear nada.

3. **Olvidarse el `rollback()`**: si solo capturás la excepción, la sesión queda rota
   (`PendingRollbackError`). El `rollback()` en **ambos** `except` deja la sesión limpia.

### Códigos HTTP usados

| Situación | Status | Por qué |
|---|---|---|
| Dato inválido en el body/query | **422** | Lo detecta Pydantic antes del endpoint |
| Recurso inexistente (o de otro usuario) | **404** | La petición es válida, no está el recurso |
| Duplicado / violación de constraint | **409 Conflict** | La petición choca con el estado actual de la BD |
| Error inesperado de BD | **500** | Fallo del servidor |

### Pruebas que lo confirmaron

- Crear `"Comida"` → **201**
- Crear `"comida"` (misma cuenta) → **409** `"Ya existe una categoria con ese nombre"`
  (la collation `ci` hace que sean iguales para el índice)
- Crear otra categoría distinta después del 409 → **201** (la sesión quedó sana gracias al `rollback()`)
- **Bonus descubierto:** `"Comida "` con espacio daba **201** → se resolvió con `str_strip_whitespace` (Sesión 1).

### ✅ Qué quedó en esta sesión

- `crear_categoria` con `try/except IntegrityError → 409` / `SQLAlchemyError → 500` + `rollback()`.
- Rama `aprendizaje/validacion` ampliada y mergeada.
- ⚠️ Quedó pendiente replicar el patrón en `actualizar_categoria` / `eliminar_categoria`
  (se hizo equivalente en gastos durante la Sesión 4).

---

## 3. Sesión 3 — Paginación, orden y filtros

### 🎯 Idea central

**Sin `ORDER BY` no hay páginas estables.** Paginar es `LIMIT` + `OFFSET`, pero
"las primeras N filas" solo tiene sentido si definís un orden. Además, los parámetros
de paginación hay que **validarlos** (`skip >= 0`, `1 <= limit <= 100`).

### El endpoint final

```python
@router.get("/gastos", response_model=list[GastoResponse], status_code=status.HTTP_200_OK)
async def obtener_gastos(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[Usuario, Depends(get_current_user)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    categoria_id: Annotated[int | None, Query(ge=1)] = None,
    desde: datetime | None = None,
    hasta: datetime | None = None,
    buscar: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
):
    query = db.query(Gasto).filter(Gasto.usuario_id == current_user.usuario_id)

    if categoria_id is not None:
        query = query.filter(Gasto.categoria_id == categoria_id)
    if desde is not None:
        query = query.filter(Gasto.fecha >= desde)
    if hasta is not None:
        query = query.filter(Gasto.fecha < hasta)       # rango semiabierto
    if buscar is not None:
        query = query.filter(
            Gasto.descripcion.ilike(f"%{escapar_like(buscar)}%", escape="\\")
        )

    return (query
            .order_by(Gasto.fecha.desc(), Gasto.gasto_id.desc())
            .offset(skip).limit(limit).all())
```

### Orden estable: `fecha DESC, gasto_id DESC`

- `fecha` tiene `server_default=func.now()` → resolución de **segundos**. Dos gastos
  creados en el mismo segundo **empatan**.
- Si dos filas empatan, MySQL puede devolverlas en cualquier orden → al paginar podés
  **repetir o saltear** filas entre página 1 y página 2.
- `gasto_id` es la PK (único, nunca empata) → **desempata** y hace el orden determinístico.
- Regla: **el `ORDER BY` termina siempre en una columna única.**

### Validar query params con `Annotated` + `Query`

```python
skip: Annotated[int, Query(ge=0)] = 0
limit: Annotated[int, Query(ge=1, le=100)] = 20
```

- `Query(...)` recibe **solo reglas** (`ge`, `le`, `min_length`, ...).
- El **default** va con `=` en la firma.
- ❌ Error que nos pasó: `Query(0, ge=0)` **y** `= 0` → FastAPI no arranca:
  `AssertionError: Query default value cannot be set in Annotated...`
- ❌ Otro error: poner las variables a nivel de módulo (fuera de la función) → no son
  parámetros del endpoint, no validan nada.

Chequeo sin levantar el servidor:

```bash
./venv/Scripts/python.exe -c "from APP.main import app; [print(p['name'], p['schema']) for p in app.openapi()['paths']['/gastos']['get']['parameters']]"
```

Si aparecen `minimum`/`maximum` en el schema, las reglas están activas.

**Efecto en el cliente:** el frontend pedía `/gastos?skip=0&limit=1000` → con `le=100`
pasaba a 422. Se actualizó a `limit=100`. Validar el contrato obliga a actualizar a los clientes.

### Construir filtros opcionales (AND)

```python
query = db.query(Gasto).filter(Gasto.usuario_id == current_user.usuario_id)  # base SIEMPRE
if categoria_id is not None:
    query = query.filter(Gasto.categoria_id == categoria_id)
```

- Los `if` son **Python** (¿vino el parámetro?); cada `.filter()` encadenado agrega un **AND** en SQL.
- `.filter(a).filter(b)` ≡ `WHERE a AND b`.
- Si un parámetro no viene (`None`), simplemente no se agrega esa condición.
- Para **OR**: `.filter(or_(a, b))` (importando `or_` de SQLAlchemy).
- ⚠️ El filtro por `usuario_id` va **siempre afuera de los `if`**: nunca se deben ver
  gastos de otro usuario aunque te pasen un `categoria_id` ajeno.

```sql
-- categoria_id=6 y desde=2026-12-01
SELECT ... FROM gasto
WHERE usuario_id = 2
  AND categoria_id = 6
  AND fecha >= '2026-12-01 00:00:00'
ORDER BY fecha DESC, gasto_id DESC
LIMIT 20 OFFSET 0
```

### Comportamiento de los filtros (verificado)

| Caso | Resultado |
|---|---|
| `categoria_id=<tuya>` | 200, solo esos gastos |
| `categoria_id=0` | **422** |
| `categoria_id=999999` | **200 `[]`** (filtrar por algo inexistente es lista vacía, no 404) |
| `categoria_id` de **otro usuario** | **200 `[]`** (no filtra por fuera de tu usuario) |
| `desde=ayer` | **422** (fecha inválida) |

### Fechas: el rango semiabierto `[desde, hasta)`

- `desde` es **inclusivo**: `fecha >= desde`.
- `hasta` es **exclusivo**: `fecha < hasta`.

**Por qué:** `hasta=2026-12-31` sin hora se interpreta como `2026-12-31 00:00:00`.
Con `<=` te dejaba afuera todo el 31 de diciembre. Con `<`:

- "todo diciembre" → `?desde=2026-12-01&hasta=2027-01-01`
- No hay que calcular `23:59:59` ni preocuparse por microsegundos.

### Búsqueda de texto: `ILIKE` y comodines

```python
Gasto.descripcion.ilike(f"%{escapar_like(buscar)}%", escape="\\")
```

- `ilike` = `LIKE` sin distinguir mayúsculas/minúsculas.
- `%` = "cualquier secuencia"; `_` = "un carácter cualquiera".
- Los gastos con `descripcion = NULL` no aparecen (en SQL `NULL LIKE ...` no es verdadero).
- Los `%` de **afuera** del `f"..."` son los "contiene" que ponés vos.

**El problema:** si el usuario escribe `%` o `_`, se interpretan como comodines.
Ejemplo: `buscar=%` devolvía **todos** los gastos con descripción.

**La solución:** escapar el texto del usuario con `escapar_like` y avisar el carácter de escape:

```python
def escapar_like(texto: str) -> str:
    texto = texto.replace("\\", "\\\\")   # 1) escapar la propia barra
    texto = texto.replace("%", "\\%")     # 2) % literal
    texto = texto.replace("_", "\\_")     # 3) _ literal
    return texto
```

- El orden importa: primero `\`, si no después duplicás las barras que agregaste.
- El `\` delante dice "el siguiente carácter es literal, no un comodín".
- `escape="\\"` (en Python es **un** backslash) le dice a SQLAlchemy que use `\` como
  carácter de escape (equivale a `ESCAPE '\'` en SQL).

Pruebas: `buscar=50%` → solo `"50% descuento"` (no `"500 pesos"`); `buscar=_` → solo
`"a_b"`; `buscar=a_b` → no trae `"axb"`.

### ✅ Qué quedó en esta sesión

- `GET /gastos` con `skip`/`limit` validados, orden determinístico y filtros.
- Filtros `categoria_id`, `desde`, `hasta`, `buscar` (con escape de comodines).
- Frontend actualizado a `limit=100` y comentario corregido.
- Rama `aprendizaje/paginacion` mergeada a `main`.

---

## 4. Sesión 4 — Dinero y base de datos

### 🎯 Idea central

**Para dinero se usa `Decimal`, nunca `float`.** La BD ya guardaba bien (`Numeric(10, 2)`
→ `Decimal`), pero los schemas lo pasaban a `float` y perdían precisión. Además se
completó el manejo de errores de BD en los endpoints de gastos.

### Por qué `float` está mal para plata

```python
print(0.1 + 0.2)          # 0.30000000000000004
print(0.1 + 0.2 == 0.3)   # False
print(1.005 * 100)        # 100.49999999999999
```

`float` usa binario (IEEE 754): decimales como `0.1` no se representan exacto, igual que
`1/3` no se puede representar exacto en decimal. En una app de gastos esos errores se
acumulan en totales y comparaciones.

| Tipo | Uso |
|---|---|
| `float` | rápido, aproximado (medidas físicas, gráficos) |
| `Decimal` | exacto en base 10 (dinero) |

En `APP/modelos/gasto.py`: `monto = Column(Numeric(10, 2), nullable=False)`.
SQLAlchemy con `Numeric` devuelve objetos **`Decimal`** en Python y MySQL guarda `DECIMAL(10,2)` exacto.

### Schemas con `Decimal`

```python
from decimal import Decimal

class GastoCreate(BaseModel):
    monto: Decimal = Field(ge=0, lt=100_000_000, max_digits=10,
                           decimal_places=2, allow_inf_nan=False)
    ...

class GastoUpdate(BaseModel):
    monto: Decimal | None = Field(default=None, ge=0, lt=100_000_000,
                                  max_digits=10, decimal_places=2, allow_inf_nan=False)
    ...

class GastoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    gasto_id: int
    monto: Decimal
    ...
```

- `max_digits=10, decimal_places=2` → espeja a `Numeric(10, 2)`: hasta 8 enteros + 2 decimales.
- `decimal_places=2` → `10.999` da **422** en vez de que MySQL lo redondee en silencio.
- `allow_inf_nan=False` → bloquea `NaN`/`Infinity`.
- **En `GastoResponse` no van restricciones**: es contrato de salida. La fuente de verdad
  es la BD; si un dato viejo fuera inconsistente, una restricción en salida daría **500**
  en vez de devolverlo. `GastoResponse` se usa en GET/POST/PUT: no es "el schema de la creación".

Pruebas: `10.50` → 201 `"10.50"`; `0.1` → `"0.10"`; `"20.35"` → 201; `10.999` → 422;
`100000000` → 422; `"abc"` → 422; `-1` → 422; en MySQL queda `Decimal('10.50')`.

### ⚠️ Consecuencia: el monto viaja como **string** en JSON

Pydantic v2 serializa `Decimal` como string (`"10.50"`) para no volver a pasar por float.
**Eso es correcto**, pero el frontend sumaba directo:

```js
const total = lista.reduce((s, g) => s + g.monto, 0);  // "0" + "10.50" + "20.35" = "010.5020.35"
```

→ mostraba `$ NaN`. **Solución en el frontend** (`cargarTodo()`):

```js
gastos = gastos.map(g => ({ ...g, monto: Number(g.monto) }));
```

- El backend sigue enviando strings exactos; la UI convierte **una sola vez** al cargar.
- Así el total, las barras por categoría y el diálogo de edición vuelven a operar con números.

> Si después de cambiar el HTML seguís viendo el comportamiento viejo: es **caché del
> navegador**. `Ctrl + Shift + R` (o `Ctrl + F5`), o F12 → Network → Disable cache.

### Manejo de errores en gastos (el patrón de la Sesión 2, aplicado a los 3 endpoints)

`crear_gasto`:

```python
@router.post("/gastos", response_model=GastoResponse, status_code=status.HTTP_201_CREATED)
async def crear_gasto(gasto: GastoCreate, db: ..., current_user: ...):
    categoria = db.query(Categoria).filter(
        Categoria.categoria_id == gasto.categoria_id,
        Categoria.usuario_id == current_user.usuario_id
    ).first()
    if not categoria:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail="Categoria no encontrada")

    nuevo_gasto = Gasto(usuario_id=current_user.usuario_id, monto=gasto.monto,
                        descripcion=gasto.descripcion, categoria_id=gasto.categoria_id)
    try:
        db.add(nuevo_gasto)
        db.commit()
        db.refresh(nuevo_gasto)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                            detail="Error de integridad al crear el gasto")
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                            detail="Error al crear el gasto")
    return nuevo_gasto
```

`actualizar_gasto`: mismo `SELECT` + 404; las asignaciones + `commit` + `refresh` van adentro del `try`; `return gasto_existente` después.
`eliminar_gasto`: `db.delete(gasto)` + `db.commit()` adentro del `try`; sin `return` (el endpoint declara `204 No Content`).
En ambos, `except IntegrityError → 409`, `except SQLAlchemyError → 500`, con `rollback()`.

**¿Por qué los `GET` no llevan `try/except` + `rollback()`?**
Porque no escriben ni hacen `commit()`: no hay transacción que deshacer, y un `SELECT`
no viola constraints (`UNIQUE`, `FK`, `CHECK`). Si se cae la conexión en un GET, FastAPI
devuelve 500 igual; un mensaje lindo para todos los endpoints se haría con un
**exception handler global** en `main.py` (como el de `RateLimitExceeded`).

**¿Por qué `IntegrityError` es 409 y no 500?**
Porque no es una falla del servidor sino un **conflicto con el estado de los datos**
(duplicado, FK, CHECK): el cliente puede corregir lo que mandó (409 Conflict).

### `GET /health`

```python
@app.get("/health", tags=["salud"])
async def health():
    return {"status": "ok"}
```

- Antes daba **404** porque herramientas (OpenCode) sondeaban `/health` en el puerto 8000 y
  el endpoint no existía. Ahora responde `200 {"status":"ok"}`.
- `/v1/models` también lo sondea OpenCode; seguirá 404 y es inofensivo (no es parte de la API).

### Ruido al apagar uvicorn: `asyncio.exceptions.CancelledError`

- Con `--reload` uvicorn corre **dos procesos** (reloader + servidor). Al apagar con `Ctrl+C`,
  el reloader cancela las tareas del servidor; en Windows/Python 3.11 a veces imprime ese
  traceback. **Es ruido de apagado, no un error de tu app.**
- Se apagó bien si el puerto se libera:
  `Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue` (sin salida = libre).
- Si queda colgado: `taskkill /PID <pid> /F`. Sin `--reload` suele no aparecer.

### ✅ Qué quedó en esta sesión

- `monto` como `Decimal` en `GastoCreate/GastoUpdate/GastoResponse` con límites acordes a la BD.
- Frontend convirtiendo `monto` a `Number` para cálculos/visualización.
- `try/except` + `rollback()` en `crear_gasto`, `actualizar_gasto`, `eliminar_gasto`.
- `GET /health` agregado en `main.py`.
- Rama `aprendizaje/dinero_db` mergeada a `main` (`19b04be`).

---

## 5. Chuleta de consulta rápida

### Códigos HTTP

| Código | Nombre | Cuándo en este proyecto |
|---|---|---|
| **200** | OK | GET/PUT exitoso |
| **201** | Created | POST creó recurso |
| **204** | No Content | DELETE exitoso |
| **401** | Unauthorized | Sin token, token inválido/expirado, login fallido |
| **404** | Not Found | Recurso inexistente o de otro usuario |
| **409** | Conflict | Duplicado, FK, CHECK, categoría con gastos |
| **422** | Unprocessable Entity | Falló la validación de Pydantic (body/query) |
| **429** | Too Many Requests | Rate limit (login: 5/minuto) |
| **500** | Internal Server Error | Error inesperado de BD |

### Patrones de código

```python
# Validación de entrada
campo: str = Field(min_length=1, max_length=100)
campo: int | None = Field(default=None, ge=1)
precio: Decimal = Field(ge=0, lt=100_000_000, max_digits=10, decimal_places=2)

# Query params validados (default en "=", reglas en Query)
skip: Annotated[int, Query(ge=0)] = 0
limit: Annotated[int, Query(ge=1, le=100)] = 20
categoria_id: Annotated[int | None, Query(ge=1)] = None
buscar: Annotated[str | None, Query(min_length=1, max_length=100)] = None
desde: datetime | None = None

# Escritura segura en BD
try:
    db.add(objeto)
    db.commit()
    db.refresh(objeto)
except IntegrityError:
    db.rollback()
    raise HTTPException(409, "...")
except SQLAlchemyError:
    db.rollback()
    raise HTTPException(500, "...")
return objeto

# Filtros opcionales
query = db.query(Gasto).filter(Gasto.usuario_id == current_user.usuario_id)
if categoria_id is not None:
    query = query.filter(Gasto.categoria_id == categoria_id)
if buscar is not None:
    query = query.filter(Gasto.descripcion.ilike(f"%{escapar_like(buscar)}%", escape="\\"))
query = query.order_by(Gasto.fecha.desc(), Gasto.gasto_id.desc()).offset(skip).limit(limit)
```

### Pydantic / FastAPI

- `model_config = ConfigDict(from_attributes=True)` → leer atributos de objetos ORM.
- `model_config = ConfigDict(str_strip_whitespace=True)` → recortar espacios de todos los `str`.
- Salida (`Response`): solo tipos. Entrada (`Create`/`Update`): restricciones.
- **Nunca** poner el default dentro de `Query(...)`/`Field(...)` si también lo ponés con `=` en `Annotated`.

### SQLAlchemy

- `.filter(a).filter(b)` → `AND`; `.filter(or_(a, b))` → `OR`.
- `.filter(a, b)` → también `AND`.
- `.order_by(col.desc())` → orden; siempre terminar en una columna única.
- `.offset(skip).limit(limit)` → paginación (siempre después de `order_by`).
- `db.commit()` confirma; `db.rollback()` deshace y sana la sesión.
- `db.refresh(obj)` recarga el objeto desde la BD (para traer defaults como `fecha`/`id`).

### Git

```bash
git switch -c aprendizaje/tema
git add archivo1 archivo2
git commit -m "Mensaje"
git switch main
git merge --no-ff aprendizaje/tema     # Vim: Esc, :wq, Enter
git push
git branch -d aprendizaje/tema
git log --oneline --graph --decorate --all
git branch -a -vv                      # ver si una rama existe o fue borrada
```

---

## 6. Problemas típicos y su causa

| Síntoma | Causa | Solución |
|---|---|---|
| 422 con `detail` en lista | Validación Pydantic (body/query) | Leer `loc` y `msg` del error |
| 404 en `GET /health` | Herramientas sondean `/health` y no existía | Endpoint agregado en `main.py` |
| La app no arranca: `Query default value cannot be set in Annotated` | Default puesto en `Query(...)` **y** con `=` | Dejar el default solo en `=` |
| La app no arranca y el parámetro "no existe" | Variable definida fuera de la función | Declararla en la firma del endpoint |
| `PendingRollbackError` | `commit()` falló y no se hizo `rollback()` | `db.rollback()` en cada `except` |
| Duplicado devuelve 500 en vez de 409 | `except SQLAlchemyError` antes que `IntegrityError` | Específico primero, genérico después |
| POST exitoso devuelve 500 | Falta `return` del objeto (devuelve `None`) | `return` después del `try/except` |
| Categorías duplicadas con espacio (`"Comida "`) | Pydantic no recorta + collation NO PAD | `str_strip_whitespace=True` en el schema |
| Total `$ NaN` en frontend | `monto` es string `"10.50"` y JS concatenaba | `Number(g.monto)` al cargar |
| Cambios en HTML no se ven | Caché del navegador | `Ctrl + Shift + R` / Disable cache |
| `CancelledError` al apagar uvicorn | Reloader de uvicorn en Windows | Inofensivo; verificar que el puerto se liberó |
| `buscar=%` devuelve todo | `%`/`_` interpretados como comodines `LIKE` | `escapar_like()` + `escape="\\"` |
| `hasta=2026-12-31` excluye el día | Se interpreta como `00:00` y era `<=` | Rango semiabierto `<` (usar día siguiente) |

---

## 7. Qué queda pendiente

Ideas para las próximas sesiones, ordenadas por prioridad:

1. **Deuda de categorías**
   - `GET /categorias` sigue con `skip: int = 0, limit: int = 5` sin validar ni `order_by`.
   - `actualizar_categoria` y `eliminar_categoria` no tienen `try/except` + `rollback()`.
2. **Testing y calidad**
   - No hay tests automatizados (`pytest` + `TestClient`). Probamos todo a mano con `/docs` y scripts.
   - Falta formateo/lint (`ruff`) y un `README`.
3. **Config y seguridad**
   - Mover configuración a `pydantic-settings`, revisar expiración/renovación de tokens,
     CORS si el frontend se sirve aparte, rate limit en más endpoints.
4. **Base de datos y modelos**
   - Alembic está en `requirements.txt` pero no hay migraciones.
   - Declarar `UniqueConstraint("usuario_id", "nombre")` con `__table_args__` en `Categoria`.
5. **Arquitectura / deploy**
   - Docker, logs, correr sin `--reload`, totales calculados en backend,
     paginación real en el frontend (hoy pide hasta 100 gastos y filtra en el cliente).
6. **Detalles funcionales**
   - `GastoUpdate` no permite cambiar `categoria_id` ni poner `descripcion: null`.
   - Respuestas 409 de gastos no probadas con caso real (el usuario de MySQL `gastos_app`
     no tiene permiso `ALTER` para crear un `CHECK` temporal).

---

## Preguntas de repaso (para autoevaluarte)

1. ¿Cuándo devuelve FastAPI 422 y cuándo 404? ¿Cómo se ve `detail` en cada caso?
2. ¿Para qué sirve `from_attributes=True` y qué schemas lo necesitan?
3. ¿Por qué `str_strip_whitespace` no se pone en `UsuarioCreate`?
4. ¿Por qué el `except IntegrityError` va antes que `except SQLAlchemyError`?
5. ¿Qué pasa si no hacés `rollback()` después de un `commit()` fallido?
6. ¿Por qué no se puede paginar de forma confiable sin `ORDER BY`? ¿Por qué el orden
   termina en `gasto_id`?
7. ¿Qué diferencia hay entre `>=`/`<` y `>=`/`<=` para `desde`/`hasta`?
8. ¿Por qué en JSON el `monto` viaja como string? ¿Dónde y cómo se convierte para la UI?
9. ¿Por qué los `GET` no necesitan `try/except` con `rollback()`?
10. ¿Por qué `buscar=%` antes traía todos los gastos y ahora no?

<details>
<summary>Respuestas cortas</summary>

1. 422: el body/query no cumple el schema → `detail` es una lista y el endpoint no se ejecuta. 404: el recurso no existe → `detail` es un string y el endpoint sí se ejecutó.
2. Para que Pydantic lea atributos de un objeto (ORM) en vez de claves de un dict. Lo usan `UsuarioResponse`, `CategoriaResponse`, `GastoResponse`.
3. Porque recortaría también la contraseña; los espacios en una contraseña son válidos.
4. Porque `IntegrityError` hereda de `SQLAlchemyError`; Python usa el primer `except` que coincide y el genérico se comería al específico.
5. La sesión queda inválida y cualquier operación posterior lanza `PendingRollbackError`; con `rollback()` vuelve a quedar sana.
6. Sin `ORDER BY` la BD no garantiza orden; si dos filas empatan en `fecha` (resolución de segundos) pueden salir en orden arbitrario y repetirse/saltarse al paginar. `gasto_id` es único y desempata.
7. Con `<=`, `hasta=2026-12-31` es medianoche del 31 y excluye todo el día; con `<` usás el día siguiente (`2027-01-01`) y el rango es semiabierto `[desde, hasta)`.
8. Para no perder precisión (JSON numérico se vuelve `float` en JS). El backend manda `"10.50"` y el frontend hace `Number(g.monto)` al cargar en `cargarTodo()`.
9. Porque no escriben ni hacen `commit()`: no hay transacción que deshacer y un `SELECT` no viola constraints.
10. Porque el `%` del usuario se interpretaba como comodín en `LIKE`. Ahora `escapar_like` lo convierte en `\%` literal y se indica `escape="\\"`.

</details>
