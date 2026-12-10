# Guía interactiva de despliegue · Biblioteca Aula

- **Autor** · Carlos Zhuzhingo
- **Verificación** · 10 de diciembre de 2026

## Despliegue verificado

Reutilicé el despliegue de Biblioteca Aula en `UBUNTUSERVER`. Comparé el SHA-256 del ZIP local con el ZIP del [PR #20](https://github.com/JAPEREZ1/Sistemas_Operativos_Mat/pull/20), ya integrado en `main`. Los dos archivos coincidieron. VirtualBox mostró la VM en ejecución, con adaptador puente y la instantánea `antes-de-practica`.

En la consola de Ubuntu comprobé que `biblioteca`, nginx, SSH y cron estaban activos. Desde Windows consulté la IP actual de la VM, `192.168.21.151`. La ruta `/api/health` devolvió `{"ok":true}` y la página mostró *El principito*, el registro guardado en la práctica inicial.

![Consola de Ubuntu con los cuatro servicios activos, la ruta de salud y el libro conservado.](guia-biblioteca-evidencia.png)

## Cómo funciona

nginx recibe tráfico HTTP en el puerto 80 y lo reenvía a Gunicorn en `127.0.0.1:8000`. Gunicorn ejecuta Flask con el usuario de servicio `biblioteca`. SQLite guarda libros y categorías en `/var/lib/biblioteca/data.db`. systemd administra el arranque y el reinicio del servicio. UFW limita la entrada a HTTP y SSH, y cron programa el respaldo diario.

La explicación del despliegue original, las pruebas de permisos y el reinicio se pueden consultar en el [informe de la Tarea 1](https://github.com/JAPEREZ1/Sistemas_Operativos_Mat/blob/main/Carlos%20Zhuzhingo/Tarea1/Informe.md).

## HTML y juegos

Descarga [guia-despliegue-biblioteca.html](guia-despliegue-biblioteca.html) y ábrelo en un navegador. La explicación y los juegos funcionan sin conexión. El enlace al catálogo en vivo requiere acceso a la misma red de la VM.

- **Ordena el despliegue.** Organiza cuatro acciones y verifica la secuencia. El juego identifica el primer paso fuera de lugar.
- **Diagnostica la falla.** Resuelve tres casos basados en las pruebas de nginx, SQLite y UFW. Cada respuesta incluye una explicación y el resultado final muestra la puntuación.

Probé en Brave el orden correcto e incorrecto, el reinicio de ambos juegos, los mensajes de diagnóstico y el cálculo de la puntuación. La guía utiliza HTML, CSS y JavaScript integrados en el mismo archivo.
