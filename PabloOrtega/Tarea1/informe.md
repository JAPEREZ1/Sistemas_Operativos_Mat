# Publicación de Estante en Ubuntu Server

**Estudiante:** Pablo Mateo Ortega Loja<br>
**Institución:** Instituto Sudamericano<br>
**Asignatura:** Sistemas Operativos · **Semestre:** 4<br>
**Fecha:** 10 de diciembre de 2026<br>
**Proyecto y servicio:** `biblioteca` · **Nombre de la aplicación:** Estante

## 1. Descripción y objetivo

Estante es un sistema web para organizar una biblioteca. Permite consultar libros, buscarlos y filtrarlos por categoría o estado. El administrador, identificado con mi nombre completo, puede crear, editar y eliminar libros, además de gestionar categorías. La información se conserva en SQLite dentro del servidor Ubuntu, por lo que cerrar el navegador o reiniciar la máquina no elimina los registros.

El objetivo de la práctica fue construir la aplicación y desplegarla como un servicio de Linux, con un usuario limitado, proxy inverso, firewall, registros y copias de seguridad. Se siguió la [consigna de la práctica publicada por el profesor](https://github.com/JAPEREZ1/Sistemas_Operativos_Mat/blob/main/Tarea1.md).

**Acceso comprobado:** <http://192.168.21.188/>. Es una dirección de la red local: la VM debe estar encendida y el equipo que visite la página debe tener acceso a esa red. No se contrató un servidor en Internet para esta actividad.

## 2. Entorno y arquitectura

| Elemento | Configuración utilizada |
|---|---|
| Equipo cliente | Windows, navegador Chrome y cliente OpenSSH |
| Máquina virtual | VirtualBox, VM `Ubuntu Server`, hostname `server-pablo` |
| Sistema invitado | Ubuntu 26.04.1 LTS |
| Recursos | 4096 MB de RAM y 2 CPU virtuales |
| Red | Adaptador puente sobre la tarjeta Wi-Fi |
| Dirección al finalizar | `192.168.21.188/23` |
| Aplicación | Python, Flask, Jinja, HTML, CSS y JavaScript |
| Ejecución | Gunicorn, dos procesos trabajadores, supervisado por systemd |
| Entrada web | Nginx, puerto TCP 80 |
| Datos | SQLite: `/var/lib/biblioteca/data.db` |
| Administración remota | SSH, puerto TCP 22 |

```mermaid
flowchart LR
    A["Navegador en Windows o celular"] -->|"HTTP · TCP 80"| B["Nginx · Ubuntu Server"]
    B -->|"127.0.0.1:8000"| C["Gunicorn · Flask"]
    C --> D["SQLite · /var/lib/biblioteca/data.db"]
    E["systemd · biblioteca.service"] -->|"inicia y supervisa"| C
    F["cron · 02:30"] --> G["SQLite .backup"]
    D --> G
    G --> H["/var/backups/biblioteca"]
```

Nginx recibe la petición y la reenvía al proceso de la aplicación. Gunicorn ejecuta Flask; Flask valida la solicitud y consulta o modifica SQLite. La respuesta vuelve al navegador a través de Nginx. El puerto 8000 escucha únicamente en `127.0.0.1`, de modo que el cliente utiliza el puerto 80. Esta separación corresponde al uso de Gunicorn detrás de un proxy descrito en la [documentación de Flask](https://flask.palletsprojects.com/en/stable/deploying/gunicorn/) y a la función de `proxy_pass` documentada por [Nginx](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_pass).

## 3. Preparación de la máquina virtual

Antes de modificar Ubuntu se tomó la instantánea **AntesPublicarSistema_20261210**, con UUID `c3d22b2d-6c88-4859-8e48-c745a340a480`. Permite volver al estado anterior si una configuración daña el entorno. También se comprobó el adaptador puente, necesario para abrir la aplicación desde Windows mediante la IP de la VM.

![Instantánea, recursos y adaptador puente](evidencias/01-instantanea-y-adaptador-puente.png)

Al comenzar, la VM estaba en otra red y tenía la dirección `192.168.1.14`. Durante la práctica cambió la conexión Wi-Fi del equipo anfitrión; se renovó DHCP en Ubuntu y obtuvo `192.168.21.188`. Por eso las evidencias iniciales muestran una IP diferente. Las pruebas finales utilizan la segunda dirección.

Se actualizaron los índices de paquetes y se instalaron las herramientas:

```bash
sudo apt update
sudo apt install -y python3 python3-venv nginx sqlite3 ufw curl unzip cron
```

`apt update` actualiza la lista de paquetes disponibles; `apt install` instala los indicados y `-y` acepta las confirmaciones. `python3-venv` permite aislar las dependencias de la aplicación. `sqlite3` administra la base de datos, `ufw` configura el firewall, `curl` comprueba respuestas HTTP y `unzip` extrae el código.

En esta VM ya había un servicio Apache utilizando el puerto 80. Se detuvo y deshabilitó ese servicio para que Nginx pudiera ocupar el puerto. Sus archivos se conservaron. Se abrió la IP inicial en Chrome y se verificó **Welcome to nginx!**.

![Nginx funcionando inicialmente, con la IP en la barra de direcciones](evidencias/02-nginx-inicial-con-ip.png)

## 4. Aplicación y base de datos

El código principal está en [biblioteca/app.py](biblioteca/app.py), con la instancia global `app = Flask(__name__)`. Las dependencias se encuentran en [requirements.txt](biblioteca/requirements.txt); las páginas están en `templates/` y los estilos, iconos y scripts en `static/`.

| Tabla | Información y relación |
|---|---|
| `categorias` | Identificador, nombre único y descripción |
| `libros` | Código único, título, autor, categoría, año, estado, notas y fecha de creación |
| Relación | `libros.categoria_id` referencia `categorias.id`: una categoría puede tener varios libros |

Se habilitaron las claves foráneas de SQLite y se impide eliminar una categoría que tenga libros asociados. Los estados posibles son disponible, prestado y reservado. Se valida la información en el servidor; las consultas reciben parámetros, en lugar de concatenar directamente el texto introducido por el usuario.

El catálogo puede consultarse sin iniciar sesión. Crear, editar y eliminar requiere autenticación y un token CSRF. Las contraseñas y la clave de firma de sesión se leen del entorno. La contraseña se comprueba mediante un hash en memoria; no está escrita en el código ni almacenada en las tablas.

Los seis libros identificados con `DEMO-` son **registros ficticios de demostración**. Se añadieron expresamente con el comando `seed-demo`; no se vuelven a insertar libros en cada arranque. El séptimo libro se creó desde el navegador para probar la persistencia.

Primero se ejecutó la aplicación en Windows. Después se verificaron diez pruebas automatizadas: ruta de salud, protección de operaciones, autenticación y cierre de sesión, CRUD, persistencia, validaciones, códigos duplicados, integridad de categorías, protección CSRF y manejo seguro de búsquedas y contenido HTML.

![Aplicación probada localmente en Windows](evidencias/03-biblioteca-probada-en-windows.png)

![Diez pruebas automatizadas aprobadas](evidencias/04-diez-pruebas-locales.png)

## 5. Usuario, rutas y permisos

Se creó el usuario de servicio y se separaron código, datos y respaldos:

```bash
sudo useradd --system --home-dir /opt/biblioteca --shell /usr/sbin/nologin biblioteca
sudo mkdir -p /opt/biblioteca /var/lib/biblioteca /var/backups/biblioteca
sudo chown -R biblioteca:biblioteca /var/lib/biblioteca /var/backups/biblioteca
sudo chmod 700 /var/lib/biblioteca
```

| Ruta | Propietario y permisos finales | Función |
|---|---|---|
| `/opt/biblioteca` | `root:biblioteca`, directorio `750` | Código y entorno virtual; el servicio puede leer y ejecutar |
| `/var/lib/biblioteca` | `biblioteca:biblioteca`, `700` | Base de datos persistente y archivos auxiliares de SQLite |
| `/var/backups/biblioteca` | `biblioteca:biblioteca`, `750` | Copias de seguridad; cada copia se crea privada |
| `/etc/biblioteca.env` | `root:biblioteca`, `640` | Variables y credenciales privadas |

**¿Por qué usar `nologin`?** La cuenta existe para ejecutar el servicio; no necesita una terminal interactiva. `nologin` impide usarla como una cuenta normal de acceso. El proceso web se ejecuta como `biblioteca`, sin privilegios de root.

**¿Qué significa `chmod 700`?** El propietario dispone de lectura, escritura y acceso al directorio (`rwx`); el grupo y los demás usuarios no tienen permisos (`---`). Se representa como `drwx------`. El administrador root conserva sus facultades de administración.

![Usuario sin login, permisos y configuración del servicio](evidencias/07-usuario-permisos-y-servicio-configurado.png)

## 6. Transferencia y primera ejecución en Ubuntu

Desde Windows se transfirió el archivo [biblioteca.zip](biblioteca.zip) mediante SCP y se comprobó su presencia en el servidor. El ZIP contiene código y ejemplos de configuración, sin credenciales, entorno virtual ni base de datos privada.

```powershell
scp biblioteca.zip pablo@192.168.21.188:~/
```

En esta práctica se utilizó una clave temporal de SSH para automatizar la transferencia. Se verificó la identidad del servidor con su clave conocida. La clave temporal se retiró al finalizar.

![Transferencia real del ZIP y verificación SHA-256 en Ubuntu](evidencias/05-transferencia-scp-del-codigo.png)

Tras extraer el proyecto y colocar sus archivos en `/opt/biblioteca`, se preparó el entorno virtual:

```bash
sudo python3 -m venv /opt/biblioteca/venv
sudo /opt/biblioteca/venv/bin/pip install -r /opt/biblioteca/requirements.txt
sudo chown -R root:biblioteca /opt/biblioteca
sudo chmod -R u=rwX,g=rX,o= /opt/biblioteca
```

Se hizo una primera ejecución temporal del servidor de desarrollo de Flask, como usuario `biblioteca`, con los datos en `/var/lib/biblioteca`. Se comprobó desde Windows en el puerto 5000 y después se detuvo. El despliegue final utiliza Gunicorn.

![Primera ejecución temporal de Flask en Ubuntu, puerto 5000](evidencias/06-primer-arranque-flask-puerto-5000.png)

## 7. Variables de entorno y servicio systemd

En `/etc/biblioteca.env` se configuraron `DATA_DIR=/var/lib/biblioteca`, `ADMIN_USER` con mi nombre completo, `ADMIN_PASSWORD` con una contraseña aleatoria y `SECRET_KEY` con una clave aleatoria estable. Los valores privados no se incluyen en el informe. [El archivo de ejemplo](biblioteca/.env.example) permite configurar otra instalación.

El [archivo biblioteca.service](biblioteca/deploy/biblioteca.service) incluye:

```ini
[Service]
User=biblioteca
Group=biblioteca
WorkingDirectory=/opt/biblioteca
EnvironmentFile=/etc/biblioteca.env
ExecStart=/opt/biblioteca/venv/bin/gunicorn --workers 2 --bind 127.0.0.1:8000 --access-logfile - --error-logfile - app:app
Restart=always
RestartSec=3
NoNewPrivileges=true
ProtectSystem=strict
ReadWritePaths=/var/lib/biblioteca
```

`User` y `Group` definen la identidad del proceso. `WorkingDirectory` ubica el proyecto y `EnvironmentFile` proporciona su configuración. `ExecStart` inicia dos trabajadores de Gunicorn y carga la instancia `app` de `app.py`. `NoNewPrivileges` limita la adquisición de privilegios y `ProtectSystem` restringe la escritura; `ReadWritePaths` permite persistir los datos en la ruta indicada.

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now biblioteca
systemctl status biblioteca --no-pager
curl http://127.0.0.1:8000/api/health
```

`enable` configura el arranque automático y `--now` lo inicia inmediatamente. La ruta de salud respondió HTTP 200 con `{"ok":true}`.

![Servicio activo y habilitado, con respuesta de salud](evidencias/11-servicio-systemd-activo.png)

## 8. Proxy inverso Nginx y firewall

Se instaló [la configuración del sitio](biblioteca/deploy/nginx-biblioteca.conf) en `sites-available/biblioteca` y se habilitó su enlace simbólico en `sites-enabled/biblioteca`. Se retiró el enlace del sitio predeterminado. El proxy usa `proxy_pass http://127.0.0.1:8000` y envía los encabezados de host, dirección del cliente y protocolo.

```bash
sudo nginx -t
sudo systemctl reload nginx
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw enable
sudo ufw status verbose
```

Se permitió SSH antes de activar el firewall para conservar la administración remota. El estado final permite únicamente TCP 22 y 80, tanto en las reglas IPv4 como IPv6; las conexiones entrantes restantes se deniegan. El puerto 8000 permanece en loopback y el servidor de desarrollo en 5000 está detenido. La configuración de reglas se apoya en la [documentación de UFW de Ubuntu](https://ubuntu.com/server/docs/how-to/security/firewalls/).

![Proxy inverso, enlace simbólico y validación correcta de Nginx](evidencias/13-nginx-proxy-y-enlace-simbolico.png)

![Firewall activo, reglas 22 y 80 y puertos en escucha](evidencias/12-firewall-activo-solo-22-y-80.png)

## 9. Comprobación de la interfaz y los registros

Desde la IP de Ubuntu se inició sesión con **Pablo Mateo Ortega Loja**. Se creó un libro, se modificaron su título y estado y se eliminó otro registro temporal con confirmación. También se comprobaron las categorías, el bloqueo del formulario de alta sin iniciar sesión, la ruta de salud y la adaptación a una pantalla de 390 píxeles de ancho.

![Aplicación en producción, IP visible y administrador con nombre completo](evidencias/08-sistema-en-produccion-con-ip-y-administrador.png)

![Categorías y cantidades de libros asociados](evidencias/09-categorias-y-libros-relacionados.png)

<details>
<summary>Ver la captura de la interfaz móvil</summary>

![Interfaz móvil comprobada](evidencias/10-interfaz-movil.png)

</details>

Se revisaron los accesos HTTP en `/var/log/nginx/access.log`, los mensajes de la aplicación con `journalctl -u biblioteca` y los procesos y la memoria con `ps` y `free`. Los accesos generados desde el navegador aparecieron en los registros.

![Registros HTTP, procesos y memoria](evidencias/15-registros-y-monitoreo.png)

## 10. Copias de seguridad

El [script biblioteca-backup](biblioteca/deploy/biblioteca-backup) utiliza `.backup` de SQLite, crea una copia con fecha y hora y verifica su integridad con `PRAGMA quick_check`. Emplea permisos privados (`umask 077`) y elimina los archivos que cumplen `-mtime +7`. La función de respaldo de SQLite permite obtener una copia consistente de la base en uso, según la [documentación de SQLite](https://www.sqlite.org/backup.html).

```bash
sudo -u biblioteca /usr/local/bin/biblioteca-backup
sudo ls -lh /var/backups/biblioteca
cat /etc/cron.d/biblioteca-backup
```

El archivo cron contiene:

```cron
30 2 * * * biblioteca /usr/local/bin/biblioteca-backup 2>&1 | /usr/bin/logger -t biblioteca-backup
```

Los campos indican minuto 30, hora 2, cualquier día, mes y día de la semana; después figuran el usuario y el comando. Se configuró la zona **America/Guayaquil**, de modo que la ejecución queda programada a las **02:30 de Ecuador**. El servicio cron está activo. Durante la práctica se ejecutaron copias manuales y se verificó que una copia incluía el libro de prueba y que `PRAGMA integrity_check` devolvía `ok`; la ejecución nocturna queda programada para cuando la VM esté encendida.

Se corrigió un problema del primer respaldo: el proceso heredaba `/home/pablo` como directorio de trabajo y `find` no podía regresar a esa carpeta privada. El script ahora cambia a su propio directorio de respaldos antes de trabajar.

![Copias creadas, programación cron y zona horaria](evidencias/14-respaldo-programado-y-copia-creada.png)

## 11. Reinicio automático al finalizar un proceso

Se identificó el proceso maestro de Gunicorn, se comprobó que correspondía a esta aplicación y se terminó con `kill -9`. Tras esperar, systemd inició otro proceso y la ruta de salud volvió a responder.

**Resultado observado:** PID inicial **30613** y PID nuevo **31150**. Cambió porque se creó un proceso nuevo. La directiva que explica la recuperación es `Restart=always`, con una espera configurada mediante `RestartSec=3`. Una parada solicitada con `systemctl stop` se respeta; la política no revierte esa orden explícita. Ese comportamiento está descrito en el [manual de systemd.service](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html).

![PID antes y después de matar el proceso, servicio recuperado](evidencias/16-reinicio-automatico-tras-matar-proceso.png)

## 12. Retos: provocar, diagnosticar y reparar

### Reto 1: detener la aplicación

Se ejecutó `sudo systemctl stop biblioteca`. El navegador recibió **502 Bad Gateway**: Nginx seguía atendiendo, pero no podía conectar con Gunicorn. Se diagnosticó con `systemctl is-active biblioteca` y el registro de errores de Nginx, que mostraba `Connection refused` hacia `127.0.0.1:8000`. Se reparó con `sudo systemctl start biblioteca` y se comprobó de nuevo la salud.

![Error 502 real en el navegador](evidencias/17-reto-servicio-detenido-error-502.png)

![Diagnóstico del servicio detenido y del proxy](evidencias/18-diagnostico-servicio-detenido.png)

### Reto 2: quitar los permisos de la carpeta de datos

Se aplicó temporalmente `chmod 000 /var/lib/biblioteca` y se reinició el servicio para que abriera la base de nuevo. Los trabajadores de Gunicorn fallaron al acceder a SQLite; `journalctl` registró **sqlite3.OperationalError: unable to open database file**. Se restauró `chmod 700 /var/lib/biblioteca`, se reinició `biblioteca` y se verificó la recuperación sin eliminar la base.

![Carpeta sin permisos y error concreto de SQLite en journalctl](evidencias/19-reto-permisos-denegados-en-datos.png)

### Reto 3: introducir una directiva inválida en Nginx

Se guardó la configuración original y se añadió `directiva_invalida_para_practica;`. `nginx -t` rechazó el archivo con **unknown directive** y **test failed**. No se recargó esa configuración inválida: Nginx mantuvo la configuración anterior. Después se restauró el archivo correcto, se validó y se recargó el servicio.

![Nginx rechaza la configuración inválida y continúa activo](evidencias/20-reto-error-de-sintaxis-nginx.png)

### Reto 4: retirar la regla de acceso web

Se eliminó temporalmente la regla `allow 80/tcp`, conservando la de SSH. Desde Windows, `curl` a la IP del servidor agotó el tiempo de conexión, con código **28**. En Ubuntu, `curl http://127.0.0.1/api/health` seguía funcionando: la aplicación estaba activa y el bloqueo afectaba a las conexiones externas. Se restableció la regla de TCP 80 y el acceso desde Windows volvió a responder.

![Conexión externa bloqueada al retirar la regla 80](evidencias/21-reto-firewall-bloquea-acceso-desde-windows.png)

![SSH permitido y respuesta interna durante el bloqueo de HTTP](evidencias/22-reto-firewall-diagnostico-desde-ubuntu.png)

## 13. Prueba final: reinicio real y persistencia

Antes del reinicio se dejó guardado el libro **Datos persistentes de Pablo Ortega**, código **PERSIST-20261210**, categoría Tecnología y estado Reservado. Se consultó directamente en SQLite y se anotó el identificador de arranque de Linux. Después se ejecutó **`sudo reboot`** y se esperó a que Ubuntu volviera a admitir SSH.

![Registro testigo y servicios habilitados antes del reinicio](evidencias/23-registro-guardado-antes-del-reinicio.png)

| Comprobación | Resultado después del reinicio |
|---|---|
| `systemctl is-active biblioteca nginx` | Ambos `active` |
| Identificador de arranque | Cambió: confirma que Ubuntu reinició |
| `/api/health` por la IP del servidor | HTTP 200 y `{"ok":true}` |
| Libro `PERSIST-20261210` | Conservó todos los campos comparados en SQLite |
| Inicio de sesión y catálogo | Funcionaron desde Windows con la IP de Ubuntu |

Identificador anterior: `f079100a-5507-4c3b-94a4-4fb6c93e6f31`.<br>
Identificador posterior: `a958d0ab-ab4a-4d2f-82f2-3a9d68b81eb2`.

![Servicios activos después de reiniciar Ubuntu](evidencias/24-servicios-activos-despues-del-reinicio.png)

![Libro conservado en el navegador después del reinicio, con IP y administrador visibles](evidencias/25-datos-conservados-despues-del-reinicio.png)

La comprobación comparó los datos del registro antes y después, además de volver a abrir el sistema desde el navegador. No se volvió a sembrar la base para obtener este resultado.

## 14. Resultado y materiales de entrega

Se completó el despliegue de la biblioteca con autenticación, CRUD y dos tablas relacionadas. El servicio quedó habilitado para arrancar con Ubuntu; Nginx publica la interfaz y el firewall conserva únicamente las reglas de SSH y HTTP. Se verificaron los respaldos manuales, la tarea cron, la recuperación del proceso, los cuatro retos y la persistencia tras un reinicio real.

La configuración corresponde al laboratorio HTTP de la consigna. Para una publicación en Internet se necesitarían HTTPS y medidas adicionales de operación. Las copias actuales están dentro de la misma VM; conservar una copia externa protegería también frente a la pérdida del disco virtual.

| Material | Archivo |
|---|---|
| Informe individual | Este documento `informe.md` |
| Código comprimido | [biblioteca.zip](biblioteca.zip) |
| Código navegable | [Carpeta biblioteca](biblioteca/) |
| Pruebas automatizadas | [tests/test_biblioteca.py](tests/test_biblioteca.py) |
| Evidencias reales | [Carpeta evidencias](evidencias/) |
| Descripción breve y acceso | [README.md](README.md) |
| Resultados de verificación | [verificacion.json](verificacion.json) |

Las credenciales, claves privadas y la base de datos de la instalación no se publican en GitHub. Se conservan por separado para utilizar la aplicación.

SHA-256 del ZIP entregado y transferido al servidor: `0008e08353da7441aada1528cf0c6302bb8a8aeacf5c4a116863531f912837e5`.
