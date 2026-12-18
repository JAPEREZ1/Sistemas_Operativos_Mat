# Probar Kernel Panic en tu PC

1. Necesitas Node 22.5 o más (`node -v`).
2. Define las variables y arranca (PowerShell): `$env:SECRET_KEY="una-clave-larga"; $env:CLAVE_ADMIN="tu-clave"; node server.js`
3. Abre http://127.0.0.1:8000 (panel admin en /admin; usa la clave que definas en CLAVE_ADMIN).

## Cómo se juega
Quiz-pelea de comandos de Linux contra 5 jefes. Acertar golpea al jefe, fallar te golpea. Cada sala sube de dificultad:

| Sala | Jefe | Nivel |
|---|---|---|
| 1 | Zombi | Comandos básicos |
| 2 | Hidra Round Robin | Archivos y texto |
| 3 | Fuga de Memoria | Permisos y procesos |
| 4 | Gemelos Deadlock | Búsqueda y servicios |
| 5 | Kernel Panic | Administración |

Cada jefe suelta una letra; las 5 forman la contraseña final `CHMOD`. Teclas: 1/2/3 responden, H pista (−15 pts).
