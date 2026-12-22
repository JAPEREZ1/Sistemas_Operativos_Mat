# Pruebas realizadas

## 1. Entorno

Las pruebas se ejecutaron en **Windows 11** con **Python 3.14.2**, **Flask 3.1.3** y servidor de desarrollo de Flask. La prueba de interfaz usó **Google Chrome sin cabeza** y **Node.js 22.17**. Gunicorn no se ejecuta en Windows.

> **No se ha probado en un Ubuntu Server real.** Gunicorn, systemd, Nginx, UFW y Netplan están escritos y revisados, pero no se arrancaron en una máquina Ubuntu durante esta entrega. Las capturas de esa instalación quedan pendientes en `ESCAPE-OS/EVIDENCIAS.md`.

## 2. Resultados resumidos

| Prueba | Comando principal | Resultado |
|---|---|---|
| Unitarias de validadores | `python -m unittest discover -s tests -p "test_*.py" -v` | 12/12 correctas |
| HTTP principal | `python tests/smoke_test.py --suite main` | 132/132 correctas |
| HTTP de expiración | `python tests/smoke_test.py --suite expiry` | 13/13 correctas |
| Concurrencia (10 jugadores) | `python tests/concurrency_test.py --players 10` | 4/4 correctas; alrededor de 1 s |
| Interfaz real en Chrome | `node tests/browser_test.mjs` | 82/82 correctas; sin errores de JavaScript |
| Sintaxis del script Ubuntu | `bash -n scripts/setup_ubuntu.sh` | Correcta |

## 3. Pruebas unitarias

Archivo: `tests/test_validators.py`. Comprueban los validadores de las cinco salas sin levantar el servidor:

- Cinco salas con identificadores 1 a 5 y puntuación máxima de 600.
- Las salas públicas no exponen respuestas, pistas ni validadores.
- Sala 1: variantes válidas de `kill`/`pkill`/`killall` y rechazo de señales incorrectas o PIDs erróneos.
- Sala 2: acepta `788` con formatos simples y rechaza otros números y texto.
- Sala 3: acepta cualquier secuencia segura completa; rechaza secuencias inseguras, incompletas o repetidas.
- Sala 4: acepta `750` y `0750`; rechaza otros valores octales.
- Sala 5: acepta `enable --now` y combinaciones de `start` y `enable`; rechaza `stop`, `disable`, comandos incompletos y otros servicios.

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

## 4. Pruebas HTTP contra el servidor

Archivo: `tests/smoke_test.py`. Se ejecutaron dos servidores: uno principal con 40 minutos y otro con `GAME_DURATION_SECONDS=5` para probar la expiración.

```bash
python tests/smoke_test.py --base-url http://127.0.0.1:8000 --admin-password "AdminPass_2026" --suite main
python tests/smoke_test.py --base-url http://127.0.0.1:8001 --admin-password "ExpiryAdmin_2026" --suite expiry
```

La suite principal comprueba:

- Las cuatro páginas y los recursos estáticos responden 200; rutas inexistentes devuelven 404; cabeceras CSP y de seguridad presentes.
- Apodos inválidos y duplicados (incluidas mayúsculas/minúsculas) se rechazan; la API sin sesión devuelve 401.
- Salas bloqueadas se rechazan con 403; el estado no contiene datos sensibles.
- Dos partidas completas: 575 puntos (pista en sala 1 y errores) y 565 puntos (pista en sala 3, secuencias seguras distintas y formatos alternativos).
- Persistencia del estado con la misma sesión y aislamiento entre sesiones.
- Ranking público ordenado y con los nuevos jugadores.
- Panel: 401 sin sesión y con contraseña incorrecta; login correcto; estadísticas; detalle por sala; CSV con BOM y 33 columnas; borrado sin CSRF (403), con CSRF incorrecto (403) y correcto (200); apodo liberado tras borrar; cierre de sesión.
- Expiración: partida marcada `expired`; respuestas y pistas rechazadas (409); reinicio con temporizador renovado; visualización y borrado desde el panel.

La suite de expiración obtuvo 13/13.

## 5. Prueba de concurrencia

Archivo: `tests/concurrency_test.py`. Diez hilos con sesiones independientes inician partida, resuelven las cinco salas en paralelo (con pistas y errores intercalados), verifican la puntuación tras una nueva petición, aparecen en el ranking y limpian sus partidas desde el panel.

```bash
python tests/concurrency_test.py --base-url http://127.0.0.1:8000 --admin-password "AdminPass_2026" --players 10
```

Resultado: **4/4 comprobaciones superadas** con el servidor de desarrollo en Windows. El tiempo total fue de 0,94 s en la primera ejecución y 1,04 s en la verificación final sobre una base de datos limpia. En Ubuntu Server se usan 2 procesos con 4 hilos y SQLite en modo WAL con `busy_timeout` de 15 s.

> La prueba con 10 jugadores usa el cupo de 10 posiciones del ranking público. Si la base de datos ya contiene muchas partidas completadas, algún jugador concurrente puede quedar fuera del top 10. Por eso la verificación final se ejecutó con una base de datos limpia; ese comportamiento es el esperado y no es un fallo.

## 6. Prueba de interfaz en Chrome

Archivo: `tests/browser_test.mjs`. Maneja Chrome real por CDP, sin paquetes npm. Comprueba:

- Portada, formulario de apodo, ranking y tarjetas de las cinco salas.
- Inicio de partida y HUD (temporizador, puntos, pistas, errores, progreso, mapa).
- Recorrido completo de las cinco salas con clics reales: pista, error, acierto, modal, fichas de comando, secuencia, panel de permisos y avance.
- Recarga real (F5) en la sala 2: conserva sala, puntos, pistas, errores, apodo y registro.
- Victoria con 575 puntos, posición, tiempo y desglose.
- Panel: login incorrecto y correcto, estadísticas, tabla, detalle, orden, búsqueda, descarga real del CSV, eliminación con confirmación y cierre de sesión.
- Sin errores de JavaScript.

```bash
ESCAPE_BASE_URL=http://127.0.0.1:8000 ADMIN_PASSWORD="AdminPass_2026" node tests/browser_test.mjs
# Guardar capturas en una carpeta:
# SHOT_DIR=instance/shots ESCAPE_BASE_URL=http://127.0.0.1:8000 ADMIN_PASSWORD="AdminPass_2026" node tests/browser_test.mjs
```

Resultado: **82/82 comprobaciones superadas**. Las capturas reales de la aplicación incluidas en `IMAGENES/` se tomaron durante esta prueba y con el mismo servidor local.

## 7. Prueba de sintaxis de scripts

```bash
bash -n scripts/setup_ubuntu.sh
```

Sin errores de sintaxis. No se ejecutó el script porque requiere root y Ubuntu.

## 8. Empaquetado

El script `scripts/build_zip.py` genera el ZIP excluyendo `.env`, `.venv`, `instance`, `__pycache__`, `.pyc`, bases de datos, logs y ZIP. Se verificó que el ZIP no incluya archivos prohibidos.

## 9. Comprobaciones pendientes

- Ejecutar el despliegue real en Ubuntu Server 22.04 LTS o posterior.
- Verificar systemd, Nginx, UFW, Netplan y Gunicorn en el servidor.
- Tomar las capturas reales de Ubuntu y guardarlas en `ESCAPE-OS/evidencias/` o en `IMAGENES/` según corresponda.
- Repetir las pruebas HTTP y de concurrencia contra Nginx en Ubuntu.
- Probar el acceso desde otro dispositivo de la red local.
- Comprobar la persistencia después de `sudo reboot`.

## 10. Nota sobre las pruebas de concurrencia

La prueba de concurrencia se hizo con el servidor de desarrollo de Flask en Windows, no con Gunicorn. Los resultados demuestran la lógica de la aplicación y SQLite en modo WAL, pero no sustituyen una prueba en el servidor Ubuntu real.
