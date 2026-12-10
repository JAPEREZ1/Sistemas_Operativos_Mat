# Guía interactiva de Biblioteca en Ubuntu Server

**Kevin Alexis Patiño Muñoz · Sistemas Operativos**

La [guía de despliegue](biblioteca.html) explica cómo llevamos Biblioteca desde un archivo ZIP hasta un catálogo disponible desde Windows. Está pensada para alguien que usa una máquina virtual por primera vez. Cada palabra clave se define en el paso donde se utiliza.

## Cómo abrirla

Desde GitHub, abre `biblioteca.html`, descarga el archivo con **Download raw file** y ábrelo con doble clic en tu navegador. La página contiene el texto, los estilos y los juegos. Funciona sin conexión y con la VM apagada. Los juegos requieren JavaScript.

## Recorrido de la guía

| Etapa | Palabras clave | Qué hicimos |
|---|---|---|
| Preparar Ubuntu | VM, instantánea, puente, SSH | Guardamos un punto de recuperación y conectamos Windows con la VM. |
| Instalar Biblioteca | scp, Flask, SQLite | Copiamos el proyecto, instalamos sus dependencias y separamos el código de los datos. |
| Mantenerla activa | Gunicorn, systemd | Ejecutamos la aplicación como servicio para que arranque con Ubuntu. |
| Recibir visitas | nginx, UFW, puertos | nginx recibe HTTP en el puerto 80 y reenvía las peticiones a Gunicorn. UFW permite HTTP y SSH. |
| Proteger los datos | respaldo, cron, persistencia | Programamos una copia diaria y comprobamos que el libro seguía disponible después del reinicio. |

## Laboratorio de Biblioteca

**Mesa de montaje.** Ordena fichas arrastrando el asa o usando los botones de flecha con ratón, teclado o pantalla táctil. Hay tres misiones: reconstruir una consulta, poner el servicio en marcha y demostrar que un libro sobrevivió al reinicio. «Probar secuencia» señala la primera posición que conviene revisar y explica por qué. Al acertar, puedes avanzar a la siguiente misión.

**Guardia de sistemas.** Atiende tres incidencias basadas en la práctica: error 502, pérdida de acceso a SQLite y bloqueo del tráfico HTTP. En cada una debes diagnosticar, reparar y verificar. Cada decisión acertada añade una observación a la consola simulada. Las decisiones equivocadas explican qué evidencia falta. Las acciones se simulan dentro del navegador.

Puedes cambiar de juego sin perder tu posición durante la sesión; cada juego tiene su propio reinicio. La guía y la ficha del libro se basan en el [informe con las evidencias del despliegue](../Tarea1/Informe.md).

## Librerías y uso sin conexión

SortableJS 1.15.6 controla el arrastre de fichas. Canvas Confetti 1.9.3 celebra las misiones resueltas y respeta la preferencia de movimiento reducido. Ambos scripts y sus licencias MIT están incluidos en el HTML. Basta descargar ese único archivo.
