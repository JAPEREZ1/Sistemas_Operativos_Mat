# Proyecto: crea y despliega tu propio escape room en Ubuntu Server

**Asignatura:** Sistemas Operativos

**Idea central:** cada estudiante diseña su propio juego web de escape room. Qué hace el juego, con qué lenguaje se programa y cómo se ve es decisión suya. Lo que se evalúa es el **despliegue**: el juego debe quedar funcionando en un Ubuntu Server, guardar los datos en ese servidor y ser accesible solo escribiendo la IP en el navegador.

| Parte | Contenido | Para quién |
|---|---|---|
| A | Enunciado y requisitos del juego | Estudiantes |
| B | Despliegue en Ubuntu Server, comando por comando | Estudiantes |
| C | Mantenimiento y solución de problemas | Estudiantes |
| D | Rúbrica de evaluación | Estudiantes y docente |


---

# PARTE A. Enunciado y requisitos

## A1. Objetivo

Construir un escape room web con temática libre (se recomienda relacionarla con Sistemas Operativos) y publicarlo en un servidor Ubuntu Server propio, de modo que cualquier persona de la red local pueda jugar entrando a `http://IP_DEL_SERVIDOR`.

## A2. Qué es un escape room web

El jugador entra, ve un reto, escribe una respuesta y, si acierta, pasa al siguiente. Cuando supera todos los retos, gana. Un temporizador limita el tiempo de la partida.

## A3. Requisitos funcionales (lo que debe hacer el juego)

| Código | Requisito |
|---|---|
| RF01 | El jugador entra con un apodo único, sin crear cuenta. |
| RF02 | La partida es individual y tiene un tiempo límite configurable. |
| RF03 | Debe tener **mínimo 5 salas (retos)**, desbloqueadas en orden. |
| RF04 | Las respuestas correctas se validan **en el servidor**, nunca en el navegador. |
| RF05 | Cada sala puede ofrecer una pista opcional que resta puntos. |
| RF06 | Si el jugador recarga la página, continúa donde estaba. |
| RF07 | El avance, los errores, las pistas y el puntaje se guardan en una **base de datos del servidor**. |
| RF08 | Existe un **panel administrativo** protegido con clave, que muestra el ranking de jugadores. |
| RF09 | Desde el panel se pueden descargar los resultados (CSV) y borrar las partidas. |

## A4. Requisitos no funcionales

| Código | Requisito |
|---|---|
| RNF01 | Funciona en la red local. Internet solo se usa para instalar paquetes. |
| RNF02 | Soporta al menos 10 jugadores simultáneos. |
| RNF03 | Se ve bien en computadora y en celular. |
| RNF04 | Arranca solo al encender el servidor y se reinicia si falla. |
| RNF05 | La clave del administrador **no está escrita en el código**. |

## A5. Libertad de diseño

Cada estudiante decide:

- La temática, la historia y el nombre del juego.
- Los retos, las respuestas y el sistema de puntaje.
- El lenguaje y el framework. Algunas opciones: Python (Flask o FastAPI), Node.js (Express), PHP, Java, Go.
- La base de datos: SQLite (la más simple), MySQL/MariaDB o PostgreSQL.
- El diseño visual.

Lo que **no** es negociable es la parte de despliegue (sección A6).

## A6. Requisitos de despliegue (lo que se evalúa)

| Código | Requisito |
|---|---|
| RD01 | El juego corre en **Ubuntu Server 22.04 LTS o posterior**, sin entorno gráfico. |
| RD02 | El servidor tiene **IP fija**. |
| RD03 | Los jugadores entran con `http://IP` (puerto 80), sin escribir puerto. |
| RD04 | Los datos se guardan en el servidor y **sobreviven a un reinicio**. |
| RD05 | El juego se ejecuta como **servicio de systemd** con un usuario sin privilegios (no root). |
| RD06 | Se usa **Nginx** como proxy inverso. |
| RD07 | El **firewall (ufw)** está activo y permite solo SSH y HTTP. |
| RD08 | Las claves y secretos están en un archivo de entorno con permisos restringidos. |
| RD09 | Tras `sudo reboot`, el juego vuelve a funcionar solo. |

## A7. Entregables

1. El juego funcionando en el servidor (se revisa en vivo).
2. El código fuente (PR a GitHub).
3. Un documento breve con los comandos que usó para desplegar, en orden, y una captura de `systemctl status` y `ufw status` en md. (PR a Github)

## A8. Ideas de retos para las salas (opcionales)

Para quien no sepa qué poner en sus salas, algunos temas de la materia:

| Tema | Idea de reto |
|---|---|
| Procesos | Identificar el padre de un proceso zombi en una tabla `ps`. |
| Planificación | Calcular el orden de finalización con Round Robin o SJF. |
| Memoria | Traducir una dirección lógica a física con paginación. |
| Interbloqueos | Hallar una secuencia segura (algoritmo del banquero). |
| Archivos | Convertir permisos `rwx` a notación octal. |
| Servicios | Escribir el comando de `systemctl` para reiniciar un servicio. |
| Redes | Interpretar la salida de `ip a` o `ss -tlnp`. |
| Usuarios | Identificar qué grupo tiene acceso a un archivo. |

Idea para unir las salas: cada sala entrega una letra y, al juntar todas, se forma una palabra que es la contraseña final.

---

# PARTE B. Despliegue en Ubuntu Server

Todos los comandos se ejecutan **en el Ubuntu Server**, por consola o por SSH. Las palabras en MAYÚSCULAS o con `mijuego` son datos que debes cambiar por los tuyos.

## B0. Cómo queda todo conectado

```text
Navegador del jugador
        │  http://IP  (puerto 80)
        ▼
      Nginx  ───►  Tu aplicación (127.0.0.1:8000)  ───►  Base de datos
   (recibe)         (corre como servicio systemd)        (archivo o servicio en el servidor)
```

Por qué esta arquitectura:

- **Nginx** atiende el puerto 80 y reenvía las peticiones a tu aplicación. Así tu app no necesita permisos especiales ni abrir puertos bajos.
- **Tu aplicación** escucha solo en `127.0.0.1:8000`, o sea, únicamente se puede llegar a ella desde el propio servidor. El mundo exterior pasa por Nginx.
- **systemd** la arranca al encender el equipo y la reinicia si se cae.

## B1. Preparar el sistema

```bash
sudo apt update
sudo apt install -y nginx ufw sqlite3 curl openssl python3 python3-venv
```

| Parte | Qué hace |
|---|---|
| `apt update` | Actualiza la lista de paquetes disponibles. No instala nada. |
| `apt install -y` | Instala los paquetes. `-y` responde "sí" a las confirmaciones. |
| `nginx` | Servidor web que recibirá las visitas. |
| `ufw` | Firewall sencillo de Ubuntu. |
| `sqlite3` | Cliente para consultar la base de datos SQLite. |
| `openssl` | La usaremos para generar claves aleatorias. |
| `python3`, `python3-venv` | Solo si tu juego es Python. Si usas Node.js, PHP u otro, instala lo que corresponda. |

## B2. Conocer los datos de red

```bash
ip -br a
ip route | grep default
```

| Comando | Qué muestra |
|---|---|
| `ip -br a` | Las interfaces de red y su IP en formato resumido. |
| `ip route \| grep default` | La puerta de enlace (el router) por la que sale el tráfico. |

Ejemplo de salida:

```text
enp0s3   UP   192.168.1.45/24
default via 192.168.1.1 dev enp0s3
```

Anota estos datos:

| Dato | Ejemplo | El tuyo |
|---|---|---|
| Interfaz | `enp0s3` | |
| IP y máscara | `192.168.1.45/24` | |
| Puerta de enlace | `192.168.1.1` | |

> **Máquinas virtuales:** si usas VirtualBox o VMware, pon el adaptador de red en modo **puente (bridge)**. En modo NAT, nadie más podrá entrar.

## B3. Poner IP fija

Un servidor necesita que su IP no cambie, o los jugadores dejarían de encontrarlo. Hay dos formas:

- **Reserva DHCP en el router:** la más segura, si tienes acceso al router.
- **Netplan en el servidor:** la que haremos aquí.

Elige una IP **libre** y fuera del rango que reparte el router (en el laboratorio, pídela al área de redes). Haz este paso desde la **consola del servidor**, no por SSH, porque la conexión se cortará al cambiar la IP.

**1. Ver el archivo de configuración y guardar una copia:**

```bash
ls /etc/netplan/
sudo cp -r /etc/netplan ~/netplan-respaldo
```

Netplan guarda la configuración de red en archivos YAML. La copia te permite volver atrás si algo sale mal.

**2. Editarlo** (el nombre puede variar, usa el que viste con `ls`):

```bash
sudo nano /etc/netplan/50-cloud-init.yaml
```

**3. Dejar este contenido con tus datos.** Usa espacios, **nunca tabulaciones**: YAML no las acepta.

```yaml
network:
  version: 2
  ethernets:
    enp0s3:
      dhcp4: false
      addresses:
        - 192.168.1.50/24
      routes:
        - to: default
          via: 192.168.1.1
      nameservers:
        addresses: [1.1.1.1, 8.8.8.8]
```

| Línea | Significado |
|---|---|
| `enp0s3` | Tu interfaz de red (la de la tabla anterior). |
| `dhcp4: false` | Desactiva la IP automática. |
| `addresses` | La IP fija que elegiste, con su máscara (`/24`). |
| `routes ... via` | La puerta de enlace (el router). |
| `nameservers` | Servidores DNS para resolver nombres de Internet. |

**4. Evitar que cloud-init regenere el archivo al reiniciar** (solo si el archivo se llama `50-cloud-init.yaml`):

```bash
echo 'network: {config: disabled}' | sudo tee /etc/cloud/cloud.cfg.d/99-disable-network-config.cfg
```

**5. Aplicar el cambio:**

```bash
sudo netplan try
ip -br a
```

`netplan try` aplica la configuración y, si no confirmas con **Enter** en unos segundos, la revierte sola. Es una red de seguridad por si te equivocaste. Después `ip -br a` confirma que la IP nueva quedó activa.

## B4. Crear el usuario de servicio y las carpetas

```bash
sudo useradd --system --no-create-home --shell /usr/sbin/nologin mijuego
sudo mkdir -p /opt/mijuego
```

| Parte | Qué hace |
|---|---|
| `useradd --system` | Crea un usuario de sistema, pensado para servicios. |
| `--no-create-home` | No crea carpeta personal. |
| `--shell /usr/sbin/nologin` | Nadie puede iniciar sesión con ese usuario. |
| `mkdir -p /opt/mijuego` | Crea la carpeta donde vivirá tu aplicación. |

**¿Por qué un usuario aparte?** Principio de mínimo privilegio. Si alguien encontrara una falla en tu juego, solo tendría los permisos de un usuario que no puede hacer casi nada, en lugar de los de root.

Copia tu proyecto a esa carpeta. Si el código está en tu carpeta personal:

```bash
sudo cp -r ~/mijuego/* /opt/mijuego/
```

Si tu juego usa Python, crea su entorno virtual e instala las dependencias:

```bash
sudo python3 -m venv /opt/mijuego/venv
sudo /opt/mijuego/venv/bin/pip install -r /opt/mijuego/requirements.txt
sudo chmod -R a+rX /opt/mijuego
```

`chmod -R a+rX` hace que todos puedan **leer** los archivos y **entrar** a las carpetas, para que el usuario `mijuego` pueda ejecutar el código.

## B5. Dónde se guardan los datos

Los datos **no** se guardan dentro de `/opt/mijuego` (el código), sino en una carpeta aparte: `/var/lib/mijuego`. Así puedes actualizar el código sin tocar los datos.

**Opción 1: SQLite (recomendada para empezar).** No hay que instalar nada más. La base es un solo archivo, por ejemplo `/var/lib/mijuego/juego.db`. En el paso B7, systemd creará esa carpeta automáticamente con los permisos correctos.

**Opción 2: MariaDB o PostgreSQL.** Más cercana a un entorno real, con un servicio aparte.

```bash
# MariaDB
sudo apt install -y mariadb-server
sudo mysql -e "CREATE DATABASE mijuego; CREATE USER 'mijuego'@'localhost' IDENTIFIED BY 'UnaClaveSegura'; GRANT ALL ON mijuego.* TO 'mijuego'@'localhost';"

# PostgreSQL
sudo apt install -y postgresql
sudo -u postgres psql -c "CREATE USER mijuego WITH PASSWORD 'UnaClaveSegura';"
sudo -u postgres createdb -O mijuego mijuego
```

Cada comando crea una base de datos llamada `mijuego` y un usuario con el mismo nombre que solo puede usar esa base. Con estas opciones, los datos viven en el servicio de base de datos y no hace falta `StateDirectory` en systemd.

## B6. Guardar las claves fuera del código

Las claves no se escriben dentro del programa, porque quien vea el código las vería. Van en un archivo de entorno que solo root puede leer:

```bash
sudo tee /etc/mijuego.env > /dev/null <<EOF
SECRET_KEY=$(openssl rand -hex 32)
CLAVE_ADMIN=CambiaEstaClave2026
DURACION_MIN=40
DB_PATH=/var/lib/mijuego/juego.db
EOF
sudo chmod 600 /etc/mijuego.env
```

| Parte | Qué hace |
|---|---|
| `tee /etc/mijuego.env` | Escribe el contenido en ese archivo (con `sudo`, que `>` solo no podría). |
| `openssl rand -hex 32` | Genera una clave aleatoria de 64 caracteres para firmar sesiones. |
| `CLAVE_ADMIN` | La clave de tu panel administrativo. Cámbiala. Usa letras y números. |
| `chmod 600` | Solo el dueño (root) puede leer y escribir el archivo. |

> El juego usa HTTP sin cifrar, así que **no reutilices** aquí una clave que uses en otro servicio.

Tu programa debe **leer** estos valores desde variables de entorno. Ejemplos:

```python
# Python
import os
clave = os.environ["CLAVE_ADMIN"]
```

```javascript
// Node.js
const clave = process.env.CLAVE_ADMIN;
```

## B7. Crear el servicio systemd

Un servicio de systemd es un archivo que le explica al sistema operativo cómo arrancar, vigilar y reiniciar tu programa.

```bash
sudo tee /etc/systemd/system/mijuego.service > /dev/null <<'EOF'
[Unit]
Description=Mi escape room
After=network.target

[Service]
User=mijuego
Group=mijuego
WorkingDirectory=/opt/mijuego
EnvironmentFile=/etc/mijuego.env
StateDirectory=mijuego
ExecStart=/opt/mijuego/venv/bin/gunicorn --workers 2 --threads 4 --bind 127.0.0.1:8000 app:app
Restart=always
RestartSec=3
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
EOF
```

| Línea | Qué significa |
|---|---|
| `After=network.target` | Arranca después de que la red esté lista. |
| `User` / `Group` | Corre con el usuario sin privilegios, no como root. |
| `WorkingDirectory` | Carpeta desde la que se ejecuta el programa. |
| `EnvironmentFile` | Carga las claves del archivo de la sección B6. |
| `StateDirectory=mijuego` | systemd crea `/var/lib/mijuego` y se lo asigna al usuario del servicio. Ahí van los datos. |
| `ExecStart` | **El comando que arranca tu programa.** Ver nota abajo. |
| `Restart=always` | Si el programa se cae, systemd lo levanta de nuevo. |
| `NoNewPrivileges`, `PrivateTmp` | Medidas de seguridad: no puede ganar privilegios y tiene su propia carpeta temporal. |
| `WantedBy=multi-user.target` | Permite que arranque automáticamente al encender el servidor. |

**Adapta `ExecStart` a tu tecnología.** Es la única línea que cambia según el lenguaje. En todos los casos la app debe escuchar en `127.0.0.1:8000`:

| Tecnología | `ExecStart` |
|---|---|
| Python + Flask (Gunicorn) | `/opt/mijuego/venv/bin/gunicorn --bind 127.0.0.1:8000 app:app` |
| Python + FastAPI | `/opt/mijuego/venv/bin/uvicorn app:app --host 127.0.0.1 --port 8000` |
| Node.js | `/usr/bin/node /opt/mijuego/server.js` (con `PORT=8000` en el `.env`) |

Para Flask, `requirements.txt` debe incluir `gunicorn`. Para FastAPI, `uvicorn`.

Activa el servicio y verifica:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now mijuego
sudo systemctl status mijuego --no-pager
```

| Comando | Qué hace |
|---|---|
| `daemon-reload` | Le pide a systemd que relea los archivos de servicio. |
| `enable` | Lo programa para arrancar con el sistema. |
| `--now` | Además lo arranca ya, sin esperar al reinicio. |
| `status` | Muestra el estado. Debe decir **`active (running)`**. |

## B8. Configurar Nginx como proxy inverso

```bash
sudo tee /etc/nginx/sites-available/mijuego > /dev/null <<'EOF'
server {
    listen 80 default_server;
    server_name _;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
EOF
```

| Línea | Qué significa |
|---|---|
| `listen 80 default_server` | Atiende el puerto 80 y responde a cualquier IP o nombre. |
| `server_name _` | Comodín: acepta cualquier dirección con la que entren. |
| `proxy_pass` | Reenvía todo a tu aplicación en el puerto 8000. |
| `proxy_set_header` | Pasa a tu app datos originales de la petición (IP del cliente). |

Publica el sitio, quita la página de bienvenida de Nginx y reinicia:

```bash
sudo rm -f /etc/nginx/sites-enabled/default
sudo ln -sf /etc/nginx/sites-available/mijuego /etc/nginx/sites-enabled/mijuego
sudo nginx -t
sudo systemctl enable nginx
sudo systemctl restart nginx
```

| Comando | Qué hace |
|---|---|
| `rm ... sites-enabled/default` | Desactiva el sitio de ejemplo que trae Nginx. |
| `ln -sf` | Crea un enlace: Nginx solo lee `sites-enabled`, y ahí "activas" lo que está en `sites-available`. |
| `nginx -t` | **Prueba la configuración** sin aplicarla. Debe decir `syntax is ok`. |
| `restart` | Aplica los cambios. |

> Si el servidor ya aloja otro sitio en el puerto 80, no ejecutes esto tal cual: usa `listen 8080;` en lugar de `listen 80 default_server;`, no borres el sitio `default` y abre el puerto 8080 en el siguiente paso.

## B9. Abrir el firewall

```bash
sudo ufw allow OpenSSH || sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw enable
sudo ufw status
```

Primero se permite SSH y **después** se activa el firewall. Si se hace al revés, el firewall bloquea tu conexión remota y te quedas fuera. `ufw status` debe mostrar activas las reglas de SSH (22) y HTTP (80).

## B10. Comprobar que todo funciona

En el servidor:

```bash
curl http://127.0.0.1/
hostname -I
```

`curl` pide la página como si fuera un navegador. Si responde con el contenido de tu juego, Nginx y tu aplicación están bien conectados. `hostname -I` muestra la IP del servidor.

Desde **otro equipo o un celular** de la misma red, abre:

- Jugadores: `http://192.168.1.50`
- Administrador: la ruta de tu panel, por ejemplo `http://192.168.1.50/admin`

Por último, la prueba definitiva del servicio:

```bash
sudo reboot
```

Espera un minuto y vuelve a abrir la dirección **sin ejecutar nada** en el servidor. Si funciona, el despliegue es correcto.

### Lista de verificación

- [ ] La IP es la misma después de reiniciar.
- [ ] El juego abre desde otro equipo de la red.
- [ ] Al recargar la página, la partida continúa.
- [ ] El panel administrativo abre con clave y muestra la partida de prueba.
- [ ] El CSV se descarga.
- [ ] Los datos siguen ahí después de `sudo reboot`.
- [ ] `sudo ufw status` muestra el firewall activo.
- [ ] Se borraron las partidas de prueba.

---

# PARTE C. Mantenimiento y solución de problemas

## C1. Comandos de uso diario

| Acción | Comando |
|---|---|
| Ver estado del juego | `sudo systemctl status mijuego` |
| Reiniciar el juego | `sudo systemctl restart mijuego` |
| Ver los últimos errores | `sudo journalctl -u mijuego -n 50 --no-pager` |
| Seguir el registro en vivo | `sudo journalctl -u mijuego -f` |
| Ver el registro de Nginx | `sudo tail -n 30 /var/log/nginx/error.log` |
| Cambiar clave o duración | `sudo nano /etc/mijuego.env` y luego reiniciar el juego |
| Ver qué escucha el puerto 8000 | `sudo ss -tlnp \| grep 8000` |

## C2. Actualizar el código

```bash
sudo cp -r ~/mijuego/* /opt/mijuego/
sudo chmod -R a+rX /opt/mijuego
sudo systemctl restart mijuego
```

Hazlo sin partidas en curso. Los datos no se pierden porque están en `/var/lib/mijuego`, no en `/opt/mijuego`.

## C3. Respaldar los datos (SQLite)

```bash
sudo sqlite3 /var/lib/mijuego/juego.db ".backup '/root/juego-$(date +%F).db'"
```

`.backup` hace una copia consistente aunque el juego esté en uso. `$(date +%F)` agrega la fecha al nombre del archivo.

## C4. Solución de problemas

| Problema | Causa probable | Solución |
|---|---|---|
| `502 Bad Gateway` | Tu aplicación no está corriendo | `sudo journalctl -u mijuego -n 50 --no-pager` y corregir el error |
| `systemctl status` dice `failed` | Error en `ExecStart` o falta una dependencia | Revisar la ruta del comando y los logs con `journalctl` |
| Abre en el servidor, pero no en otros equipos | Firewall o red en modo NAT | `sudo ufw status` y usar modo puente en la VM |
| Funciona en PC pero no en celulares | El Wi-Fi aísla a los clientes entre sí | Pedir a redes que desactive el aislamiento, o usar otro router |
| El navegador no conecta | Se escribió `https://` | Usar `http://` completo |
| Aparece "Welcome to nginx" | El sitio `default` sigue activo | Repetir el paso B8 y reiniciar Nginx |
| `Permission denied` al escribir la base | El usuario del servicio no puede escribir | Usar `StateDirectory=mijuego` y la ruta `/var/lib/mijuego/...` |
| `KeyError` al arrancar | Falta una variable en el `.env` | Revisar `/etc/mijuego.env` y reiniciar |
| La IP cambió | La IP fija no quedó aplicada | Repetir B3 y revisar con `ip -br a` |
| `nginx -t` da error | Falta un `;` o una llave `}` | Leer la línea que indica el mensaje |

---

# PARTE D. Rúbrica de evaluación (100 puntos)

| Criterio | Puntos | Qué se verifica |
|---|---|---|
| Juego funcional | 20 | Al menos 5 salas, validación en servidor, pistas y puntaje. |
| Persistencia de datos | 15 | Datos en el servidor, sobreviven al reinicio. |
| Panel administrativo | 15 | Acceso con clave, ranking, CSV y borrado. |
| IP fija y acceso por IP | 10 | `http://IP` funciona desde otro equipo. |
| Servicio systemd | 15 | Usuario sin privilegios, arranque automático, reinicio ante fallos. |
| Nginx y firewall | 10 | Proxy inverso correcto, `ufw` activo solo con SSH y HTTP. |
| Seguridad básica | 5 | Clave fuera del código, archivo `.env` con permisos `600`. |
| Documentación | 10 | Comandos en orden y capturas de evidencia. |     
---