# DeployLab · Del código al servidor

Página educativa de **Pablo Mateo Ortega Loja**, Instituto Sudamericano, Sistemas Operativos.

Explica el despliegue de la biblioteca Estante con Ubuntu Server, Nginx, Gunicorn, Flask, SQLite, systemd, UFW y respaldos. Contiene un recorrido visual de una petición, diez etapas explicadas, preguntas frecuentes y tres juegos:

1. **Ordena el despegue:** ordenar ocho etapas, arrastrando o usando botones.
2. **Rescate del servidor:** diagnosticar y solucionar cuatro incidentes simulados.
3. **Quiz relámpago:** seis preguntas con explicaciones; se requieren cinco aciertos para completar la misión.

Cada misión suma 100 XP una sola vez. El progreso se conserva en `localStorage` del navegador y se puede reiniciar. Las partidas no modifican los servicios ni la base de datos. El botón **Comprobar biblioteca** sí hace una petición real a `/api/health`.

## Acceso

- Página educativa: **http://192.168.21.188/aprende/**
- Biblioteca: **http://192.168.21.188/**

La VM de Ubuntu debe estar encendida y el dispositivo debe tener acceso a su red. Si cambia la IP por DHCP, la página publicada utiliza automáticamente el origen desde el que se abre. Para averiguar la IP actual, ejecuta `hostname -I` en Ubuntu.

## Archivo y funcionamiento

`index.html` contiene el HTML, CSS, iconos SVG y JavaScript. No necesita instalar librerías ni cargar recursos de Internet. Puedes descargarlo desde el pie de la página o abrirlo como archivo local. Los juegos también funcionan sin conexión; la comprobación de salud requiere conexión al servidor y, fuera de su origen, puede estar limitada por las reglas del navegador.

Nginx sirve la página desde `/var/www/despliegue-interactivo` mediante la ruta `/aprende/`. La raíz `/` mantiene el proxy a la aplicación Flask existente. No se abren puertos adicionales y no se cambia la base de datos.

## Cómo presentarlo

1. Abre la dirección terminada en `/aprende/`.
2. Pulsa **Simular petición** y explica el papel del navegador, Nginx, Gunicorn/Flask y SQLite.
3. Selecciona etapas en **Paso a paso** y enseña las comprobaciones de servicio, firewall y respaldo.
4. Abre los tres juegos; cada respuesta ofrece retroalimentación.
5. Usa **Comprobar biblioteca** para consultar su ruta de salud y **Ver biblioteca** para abrir Estante.

Para repetir la demostración desde cero, utiliza **Reiniciar progreso**. Los comandos de la guía son ejemplos para estudiar y adaptar; la página no los ejecuta.
