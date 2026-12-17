# Ubuntu Aula · Presentación HTML interactiva

**Pablo Mateo Ortega Loja · Instituto Sudamericano · Sistemas Operativos.**

Presentación de 24 diapositivas organizada según la pizarra del profesor:

1. **Información necesaria:** cliente y servidor, terminal, carpetas, sudo, IP, máscara, gateway, DNS, IP fija y DHCP, usuarios, grupos, permisos rwx y MariaDB.
2. **Diagramas explicativos:** petición web, permisos de acceso, asignación DHCP y mapa de conceptos.
3. **Juegos de evaluación al final:** relacionar seis conceptos, resolver cuatro casos de permisos y completar una trivia de diez preguntas.

## Abrir y compartir

**En Ubuntu Server:** <http://192.168.21.188/presentacion/>.

La VM debe estar encendida y tus compañeros necesitan acceso a la misma red. La dirección puede cambiar por DHCP; se consulta en Ubuntu con `hostname -I`.

**Sin Ubuntu:** abre `index.html` con Chrome o envíalo como documento a tus compañeros. El archivo contiene estilos, iconos y JavaScript, y los juegos funcionan sin conexión a Internet ni al servidor.

## Controles de presentación

| Control | Acción |
|---|---|
| Anterior / Siguiente | Cambiar de diapositiva |
| Flechas izquierda y derecha | Cambiar de diapositiva con el teclado |
| Home / End | Ir a portada o cierre |
| F o botón de pantalla completa | Entrar o salir de pantalla completa, si el navegador lo permite |
| I o Índice | Elegir una diapositiva o bloque |
| N o Guion | Mostrar las notas para explicar con tus palabras |
| Escape | Cerrar el guion o un diálogo |
| Deslizar horizontalmente | Navegar en móvil fuera de los controles interactivos |

En pantallas pequeñas, la diapositiva se puede desplazar verticalmente para leer todo su contenido. El enlace conserva la diapositiva actual mediante `#diapositiva-N`.

## Juegos y puntuación

- **Conecta el concepto:** seis parejas; se completa al acertar todas. Permite volver a intentar una pareja.
- **Permiso o denegado:** cuatro situaciones; se completa con tres o más aciertos. Incluye explicaciones.
- **Ruleta del saber:** diez preguntas por partida, seleccionadas de un banco de trece y repartidas entre Linux, redes, permisos y datos. Se completa con siete o más aciertos.

Cada misión completada suma 100 XP una sola vez, hasta 300 XP. Las partidas pueden repetirse y los resultados se guardan solo en el navegador mediante `localStorage`; no son una calificación centralizada ni se guardan en el servidor. En la última diapositiva se pueden reiniciar.

Los comandos, los resultados de terminal y los mensajes de red son ejemplos o simulaciones. La presentación no ejecuta órdenes ni modifica usuarios, servicios, bases de datos o configuración de red.

## Contenido técnico

Se aclararon algunas simplificaciones del material original:

- La terminal también puede utilizarse dentro de un escritorio gráfico o mediante SSH.
- Una concesión DHCP puede renovarse con la misma IP; también existen reservas DHCP.
- `-aG` conserva los grupos suplementarios anteriores al añadir otros.
- `x` en un directorio significa acceso o búsqueda; en un archivo significa ejecución.
- Las cuentas de Linux son independientes de las de MariaDB.
- `CREATE USER` y `GRANT` no requieren añadir `FLUSH PRIVILEGES` después para aplicar esos cambios.
- La configuración ISC DHCP se identifica como ejemplo heredado y se enlaza la alternativa Kea.
- En el diagrama web, el backend realiza las consultas a MariaDB.

Las diapositivas y el diálogo **Fuentes y material** enlazan documentación oficial de Ubuntu, MariaDB e ISC. El material de clase utiliza Apache y MariaDB como temas de estudio. La presentación se sirve como contenido estático mediante Nginx y no instala esos servicios.

## Archivos

- `index.html`: presentación autónoma para abrir, descargar o compartir.
- `plantilla.html` y `fuente/`: archivos editables de contenido, diseño e interacciones.
- `generar.py`: valida la sintaxis JavaScript con Node y genera el HTML autónomo.
- `evidencias/`: capturas de la presentación y los juegos.
- `verificacion.json`: resultados de las pruebas de navegación e interacciones.
- `despliegue.json`: constancia de la publicación en Ubuntu.

Para reconstruir el HTML después de editar el contenido:

```powershell
python generar.py
```

## Fuentes

- [Ubuntu: usuarios y grupos](https://ubuntu.com/server/docs/how-to/security/user-management/).
- [MariaDB: GRANT](https://mariadb.com/docs/server/reference/sql-statements/account-management-sql-statements/grant).
- [Ubuntu: configuración ISC DHCP](https://ubuntu.com/server/docs/how-to/networking/install-isc-dhcp-server/).
- [ISC: estado de mantenimiento de ISC DHCP](https://www.isc.org/dhcp/).
- [Ubuntu: Kea](https://ubuntu.com/server/docs/how-to/networking/install-isc-kea/).
