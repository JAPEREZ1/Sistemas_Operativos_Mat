# Manual de usuario

## 1. Acceso al juego

Abre en el navegador la dirección del servidor:

- En local: `http://127.0.0.1:8000/`
- En Ubuntu Server: `http://IP_DEL_SERVIDOR/`

No hace falta crear una cuenta ni recordar una contraseña. Solo se pide un apodo.

## 2. Inicio de partida

1. En la portada, escribe un apodo único.
2. El apodo admite letras, números, espacios, punto, guion y guion bajo, con una longitud de 3 a 16 caracteres.
3. Pulsa **Comenzar misión**.
4. El servidor crea tu jugador y tu partida. Si el apodo ya existe (sin distinguir mayúsculas), se muestra un aviso.
5. Si ya tenías una partida en curso, la portada permite continuar donde quedaste.

## 3. Pantalla de juego

La pantalla de juego muestra:

- Tu apodo, la puntuación actual y el número de pistas y errores.
- Un temporizador de 40 minutos por defecto. Cambia de color en los últimos 5 minutos y en el último minuto.
- Una barra de progreso con las cinco salas.
- El mapa lateral con el estado de cada sala (resuelta, actual o bloqueada).
- La historia, la pista visual, la actividad interactiva y el campo de respuesta de la sala actual.
- Un registro de actividad.

## 4. Reglas

- Las cinco salas se resuelven en orden. No se puede responder una sala bloqueada.
- Cada sala tiene una puntuación base. Si usas la pista opcional, se descuenta su penalización al resolver la sala.
- Las respuestas incorrectas no restan puntos, pero aumentan el contador de errores y quedan registradas.
- La puntuación máxima es de 600 puntos.
- El temporizador no se detiene al recargar la página: el servidor guarda la hora de inicio y la de caducidad.
- Al agotarse el tiempo, la partida queda bloqueada y se ofrece **Reintentar misión**.
- El progreso se guarda en el servidor. Si recargas la página o vuelves más tarde con la misma sesión, continúas en la misma sala con los mismos puntos, pistas y errores.
- Al completar la quinta sala se muestra la pantalla de victoria con la puntuación, la posición en el ranking, el tiempo, las pistas, los errores y el desglose por sala.

## 5. Las cinco salas

| Sala | Tema | Puntos base | Penalización por pista |
|---|---|---|---|
| 1. El proceso perdido | Procesos de Linux | 100 | 25 |
| 2. La memoria oculta | Administración de memoria | 120 | 30 |
| 3. El bloqueo del sistema | Interbloqueos | 140 | 35 |
| 4. Los permisos secretos | Permisos de archivos Linux | 110 | 30 |
| 5. El núcleo del sistema | Servicios de Linux | 130 | 35 |

Las respuestas de referencia y la explicación de cada sala están en [05. Explicación de las cinco salas](05-Explicacion-de-las-Cinco-Salas.md). La interfaz solo muestra la pista si el jugador la solicita.

## 6. Actividades interactivas

- **Fichas de comando:** pulsa las piezas para construir el comando. Puedes editar el texto antes de comprobarlo y volver a pulsar una ficha para quitarla.
- **Panel de permisos:** activa o desactiva los nueve permisos y observa la vista previa simbólica.
- **Fichas de secuencia:** pulsa los procesos en el orden que elijas. Vuelve a pulsar uno para quitarlo.
- **Tablas de memoria y del banquero:** son datos de la sala; no se editan.

## 7. Ranking y victoria

El ranking público de la portada muestra como máximo diez jugadores. Se incluye la mejor partida completada de cada jugador, ordenada por puntuación descendente y, en caso de empate, por menor tiempo.

La pantalla de victoria muestra también el desglose de puntos por sala, las pistas usadas y los errores cometidos.

## 8. Después de terminar o expirar

- Si completas la misión, puedes volver a la portada y consultar el ranking.
- Si el tiempo expira, puedes pulsar **Reintentar misión** para crear una nueva partida con el mismo apodo.
- Si compartes equipo con otra persona, cierra la sesión del navegador o usa una ventana privada para iniciar con otro apodo.

## 9. Preguntas frecuentes

**¿Necesito registrarme?** No. Solo se usa un apodo único y una sesión del navegador.

**¿Puedo recargar la página?** Sí. El progreso está en la base de datos y se recupera al cargar de nuevo.

**¿La pista es obligatoria?** No. Es opcional, pero resta puntos de la sala.

**¿Qué pasa si respondo mal?** Se registra un error y puedes intentarlo de nuevo. No pierdes puntos.

**¿El temporizador se pausa al cerrar el navegador?** No. La partida sigue su curso hasta completarse o expirar.

**¿Por qué no veo el botón de administración?** El panel está en `/admin` y requiere la contraseña administrativa. No es parte del juego del jugador.
