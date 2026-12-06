# Práctica: Publica tu propio sistema en un servidor Ubuntu

Hasta ahora hemos trabajado con sistemas que corren en nuestro computador. En esta práctica van a dar el paso que da un desarrollador en la vida real: **construir un sistema web y dejarlo funcionando en un servidor Linux**, con sus datos guardados ahí, disponible para cualquiera que entre desde el navegador.

Cada uno va a desarrollar **su propio sistema** y lo va a desplegar paso a paso en su máquina virtual con Ubuntu Server. Lo que veamos en clase (instalar programas, usuarios, permisos, servicios, nginx, firewall) lo van a aplicar a su proyecto.

---

## 1. Qué tienen que construir

Un sistema web sencillo, **de la temática que ustedes elijan** (inventario, biblioteca, tareas, citas médicas, quiz, reservas, etc.). Lo importante no es lo complejo que sea, sino que **funcione bien y quede bien desplegado**.

### Requisitos obligatorios del sistema

1. **Lenguaje y herramientas:** Python con Flask y base de datos SQLite.
2. **Guardado de datos:** los datos deben guardarse en una base de datos SQLite dentro del servidor, no en el navegador ni en variables que se pierdan al reiniciar.
3. **Al menos dos tablas** relacionadas entre sí (por ejemplo, `usuarios` y `tareas`).
4. **CRUD completo** de al menos una tabla: crear, ver, editar y eliminar registros desde la página web.
5. **Inicio de sesión:** una zona de administrador protegida con usuario y contraseña. Sin iniciar sesión no se pueden crear, editar ni borrar datos.
6. **Contraseña segura:** la contraseña del administrador **no puede estar escrita dentro del código**. Debe leerse desde una variable de entorno (`ADMIN_USER` y `ADMIN_PASSWORD`).
7. **Ruta de salud:** una dirección `/api/health` que responda `{"ok": true}`. La usaremos para comprobar que el servicio está vivo.
8. **Carpeta de datos configurable:** la ruta donde se guarda la base de datos debe leerse de la variable de entorno `DATA_DIR`. Así, en su computador pueden usar una carpeta local y en el servidor `/var/lib/miapp`.
9. **Archivo `requirements.txt`** con todas las librerías que usa el proyecto, incluyendo `flask` y `gunicorn`.
10. **Interfaz presentable:** formularios claros, mensajes cuando algo sale bien o mal, y que se vea ordenado en el navegador del celular y del computador.

### Estructura mínima del proyecto

```
miapp/
├── app.py
├── requirements.txt
├── templates/      (páginas HTML)
└── static/         (CSS, imágenes, JS)
```

> **Importante:** su archivo principal debe llamarse `app.py` y la aplicación Flask debe llamarse `app` (`app = Flask(__name__)`). Así el servidor sabrá cómo arrancarlo.

### Cómo leer las variables de entorno en Python

```python
import os

DATA_DIR = os.environ.get("DATA_DIR", ".")
ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")
DB_PATH = os.path.join(DATA_DIR, "data.db")
```

Prueben primero en su computador que todo funciona **antes** de subirlo al servidor.

---

## 2. Qué van a entregar

Con **su nombre completo como usuario administrador** del sistema, entreguen capturas de pantalla de:

1. `systemctl status miapp` mostrando el servicio en **active (running)**.
2. `sudo ufw status verbose` mostrando el firewall activo con solo los puertos 22 y 80.
3. `ls -ld /var/lib/miapp` mostrando el dueño y los permisos.
4. `ls -lh /var/backups/miapp` mostrando al menos una copia de seguridad.
5. El sistema funcionando en el navegador usando la **IP del servidor** (que se vea la barra de direcciones).
6. El resultado de la prueba final: después de `sudo reboot`, el sistema sigue funcionando y los datos siguen ahí.

Además, el **código del proyecto** (el `.zip`) y un párrafo breve explicando qué hace su sistema.

---

## 3. Antes de empezar

- **Tomen una instantánea de la VM** (VirtualBox → Máquina → Tomar instantánea). Si algo se rompe, vuelven al punto inicial sin perder el trabajo.
- Configuren la red de la VM en **Adaptador puente** para poder entrar desde su PC.
- En todos los comandos, **cambien `miapp` por el nombre corto de su proyecto** (en minúsculas y sin espacios, por ejemplo `biblioteca`). Úsenlo siempre igual.
- Los comandos con `sudo` piden contraseña; al escribirla no se ve nada, es normal.

---

## 4. Pasos de despliegue

### Etapa 1: Instalar los programas

```bash
sudo apt update
sudo apt install -y python3 python3-venv nginx sqlite3 ufw curl unzip
```

- `apt update` actualiza la lista de paquetes; `apt install` instala.
- `-y` responde "sí" automáticamente.

**Comprueben:** abran `http://IP-DE-SU-VM` en el navegador de su PC. Debe aparecer **"Welcome to nginx!"**.

```bash
systemctl status nginx      # para salir: tecla q
```

---

### Etapa 2: Usuario del servicio, carpetas y permisos

Cada servicio corre con su propio usuario, con los mínimos permisos posibles.

```bash
sudo useradd --system --home-dir /opt/miapp --shell /usr/sbin/nologin miapp
sudo mkdir -p /opt/miapp /var/lib/miapp /var/backups/miapp
sudo chown -R miapp:miapp /var/lib/miapp /var/backups/miapp
sudo chmod 700 /var/lib/miapp
ls -ld /var/lib/miapp
```

| Carpeta | Para qué sirve |
|---|---|
| `/opt/miapp` | El programa (el código) |
| `/var/lib/miapp` | Los datos (la base de datos) |
| `/var/backups/miapp` | Las copias de seguridad |
| `/etc` | Configuración |
| `/var/log` | Registros |

**Responde en tu informe:** ¿por qué el usuario `miapp` tiene `nologin`? ¿Qué significa `chmod 700`?

---

### Etapa 3: Llevar el proyecto a la VM

En **PowerShell de su PC**, desde la carpeta donde está el zip:

```bash
scp miapp.zip SU_USUARIO@IP-DE-SU-VM:~/
```

En la VM:

```bash
cd ~
unzip miapp.zip
ls
sudo cp -r miapp/* /opt/miapp/
ls -l /opt/miapp
```

> Ajusten la ruta según cómo quedó su carpeta al descomprimir. Lo importante es que `app.py`, `requirements.txt`, `templates/` y `static/` queden dentro de `/opt/miapp/`.

---

### Etapa 4: Entorno virtual y primera ejecución

Un **entorno virtual** aísla las librerías de su app del resto del sistema.

```bash
cd /opt/miapp
sudo python3 -m venv venv
sudo ./venv/bin/pip install -r requirements.txt
sudo chown -R root:miapp /opt/miapp
sudo chmod -R u=rwX,g=rX,o= /opt/miapp
```

Ahora ejecuten la app **como el usuario del servicio**:

```bash
sudo -u miapp env DATA_DIR=/var/lib/miapp ADMIN_USER=admin ADMIN_PASSWORD=cambiame /opt/miapp/venv/bin/python /opt/miapp/app.py
```

Abran `http://IP-DE-SU-VM:5000` (o el puerto que use su app). Si funciona, ¡bien! Pero este es un servidor de desarrollo y se cae al cerrar la terminal. Deténganlo con `Ctrl+C`.

> Si el navegador no abre, revisen que su `app.py` escuche en todas las interfaces: `app.run(host="0.0.0.0", port=5000)`. Para el paso siguiente (gunicorn) esto ya no será necesario.

En una segunda sesión SSH pueden ver el proceso y el puerto:

```bash
ss -tlnp | grep 5000
ps aux | grep app.py
```

---

### Etapa 5: Convertir la app en un servicio (systemd)

Un servicio arranca solo, se reinicia si falla y deja registros.

**1. Archivo de variables de entorno:**

```bash
sudo nano /etc/miapp.env
```

Escriban lo siguiente (cambien la contraseña por una suya). Guardar: `Ctrl+O`, Enter. Salir: `Ctrl+X`.

```
DATA_DIR=/var/lib/miapp
ADMIN_USER=admin
ADMIN_PASSWORD=PonganUnaContraseñaSegura
```

```bash
sudo chown root:miapp /etc/miapp.env
sudo chmod 640 /etc/miapp.env
```

**2. Archivo del servicio:**

```bash
sudo nano /etc/systemd/system/miapp.service
```

```ini
[Unit]
Description=Mi aplicacion web
After=network.target

[Service]
User=miapp
Group=miapp
WorkingDirectory=/opt/miapp
EnvironmentFile=/etc/miapp.env
ExecStart=/opt/miapp/venv/bin/gunicorn --workers 2 --bind 127.0.0.1:8000 app:app
Restart=always
RestartSec=3
NoNewPrivileges=true
ProtectSystem=strict
ReadWritePaths=/var/lib/miapp

[Install]
WantedBy=multi-user.target
```

Lean el archivo línea por línea: `User=` (quién lo corre), `ExecStart=` (el comando), `Restart=always` (se levanta solo), `ReadWritePaths=` (único lugar donde puede escribir).

**3. Activarlo:**

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now miapp
systemctl status miapp
curl http://127.0.0.1:8000/api/health
journalctl -u miapp -n 20 --no-pager
```

El `curl` debe responder `{"ok": true}`. Si el servicio falla, `journalctl` les dirá por qué.

**Ejercicio:** maten el servicio y véanlo revivir.

```bash
ps aux | grep gunicorn          # tomen el PID del primero
sudo kill -9 PID
sleep 4; systemctl status miapp
```

**Responde en tu informe:** ¿qué pasó con el PID? ¿Qué línea del archivo `.service` explica ese comportamiento?

---

### Etapa 6: nginx como puerta de entrada (proxy inverso)

nginx recibe en el puerto 80 y reenvía a su app en el puerto 8000.

```bash
sudo nano /etc/nginx/sites-available/miapp
```

```nginx
server {
    listen 80;
    server_name _;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

Actívenlo:

```bash
sudo ln -s /etc/nginx/sites-available/miapp /etc/nginx/sites-enabled/miapp
sudo rm /etc/nginx/sites-enabled/default
ls -l /etc/nginx/sites-enabled       # fíjense: es un enlace simbólico
sudo nginx -t                        # revisa la sintaxis ANTES de aplicar
sudo systemctl reload nginx
```

Abran `http://IP-DE-SU-VM`: ya debe verse **su sistema**.

---

### Etapa 7: Firewall

Solo se abren los puertos necesarios.

```bash
sudo ufw allow 22/tcp     # PRIMERO SSH, si no se quedan sin acceso
sudo ufw allow 80/tcp
sudo ufw enable           # pide confirmar con y
sudo ufw status verbose
```

> ⚠️ **Nunca** activen `ufw enable` sin haber permitido antes el puerto 22.

---

### Etapa 8: Registros y monitoreo

```bash
sudo tail -f /var/log/nginx/access.log    # abran la página y vean aparecer las visitas
journalctl -u miapp -f                    # registros de la app en vivo
top                                       # procesos (salir con q)
```

Usen su sistema desde el navegador y observen cómo cada petición pasa por el registro. Salgan con `Ctrl+C`.

---

### Etapa 9: Copias de seguridad automáticas (cron)

**1. El script de respaldo:**

```bash
sudo nano /usr/local/bin/miapp-backup
```

```bash
#!/bin/bash
set -e
DB=/var/lib/miapp/data.db
DEST=/var/backups/miapp
sqlite3 "$DB" ".backup '$DEST/data-$(date +%F_%H%M).db'"
find "$DEST" -name 'data-*.db' -mtime +7 -delete
```

> Si su base de datos tiene otro nombre que `data.db`, cámbienlo en la variable `DB`.

```bash
sudo chmod +x /usr/local/bin/miapp-backup
sudo -u miapp /usr/local/bin/miapp-backup      # ejecútenla a mano
ls -lh /var/backups/miapp
```

**2. Programarla todos los días a las 02:30:**

```bash
echo '30 2 * * * miapp /usr/local/bin/miapp-backup 2>&1 | logger -t miapp-backup' | sudo tee /etc/cron.d/miapp-backup
```

Formato de cron: `minuto hora día mes día-semana usuario comando`.

> Se usa `| sudo tee` porque `sudo echo > archivo` **no funciona**: la redirección la hace su usuario normal, no root.

---

### Etapa 10: La prueba final

```bash
sudo reboot
```

Cuando la VM vuelva, conéctense por SSH y ejecuten:

```bash
systemctl is-active miapp nginx      # debe decir: active  active
```

Abran la página: **el sistema debe estar funcionando y los datos que guardaron antes del reinicio deben seguir ahí.** Eso es un servidor.

---

## 5. Retos "rompe y arregla" (1 PE -> 2M)

Con la instantánea tomada, prueben romper cosas a propósito y descubran cómo diagnosticarlas. Anoten qué vieron y cómo lo arreglaron.

1. `sudo systemctl stop miapp` → ¿qué error ve el navegador? ¿Cómo lo diagnostican?
2. Quiten el permiso del usuario `miapp` sobre `/var/lib/miapp` → ¿qué falla y dónde se ve en `journalctl`?
3. Escriban mal una línea de la configuración de nginx → ¿qué dice `nginx -t`?
4. Borren la regla `ufw allow 80/tcp` → ¿la página abre desde afuera?

---

## 6. Cómo se evaluará

| Criterio | Qué se revisa |
|---|---|
| Buenas prácticas | Contraseña en variable de entorno, no en el código |
| Despliegue | Servicio activo, nginx, firewall, usuario y permisos correctos |
| Copias de seguridad | Script funcionando y tarea programada |
| Prueba final | El sistema sobrevive al reinicio con sus datos |
| Evidencias | Capturas completas, con su nombre como administrador |
| Informe y retos | Respuestas a las preguntas y resolución de los retos |

¡Éxitos! Si algo falla, no se desesperen: **lean el mensaje de error y revisen `journalctl`**, casi siempre ahí está la respuesta.