# Parte C · Gestión, alertas, login y diseño

**Archivos:** `agrovivo/pages/parcelas.py`, `pages/alertas.py`, `pages/login.py`, `components/layout.py`, `services/alertas.py`.
**Ya funciona:** menú adaptable, alta de parcelas, lista de alertas con "Resuelta", alertas por umbral al recibir lecturas.
**Depende de A** para el login real (hasta entonces, usa el `POST /api/auth/login` actual).

## Tareas (en orden)
1. **Login y roles:** página `/login`, guardar el usuario en un `State`, ocultar botones de editar al `tecnico`, redirigir si no hay sesión.
2. **CRUD completo de parcelas:** editar, borrar con confirmación, cultivo y superficie.
3. **CRUD de sensores por parcela** y edición de **umbrales** (mín/máx) con validación; mostrar la clave API del sensor solo al agricultor.
4. **Alertas mejoradas** (`services/alertas.py`): no repetir la misma alerta seguida, severidad (aviso/crítica), historial con filtros, contador rojo en el menú.
5. **Diseño y responsive de toda la app** (`components/layout.py`): menú hamburguesa en móvil, tema claro/oscuro, logo, estados vacíos y de error coherentes.
6. **Exótico:** alertas inteligentes (p. ej. helada si temperatura < 3 ºC y bajando), calendario de cultivo por parcela, registro de actividad (quién cambió qué).
7. Tests de `evaluar()` y de los permisos por rol.

## Prompt de arranque
> Soy la parte **C** del proyecto SQLGang. Lee `AGENTS.md`, `docs/contrato.md` y `docs/PLAN-C.md`, haz `git pull` y empieza por la primera tarea sin terminar. Hazla tú, con tests, y ábreme un PR.
