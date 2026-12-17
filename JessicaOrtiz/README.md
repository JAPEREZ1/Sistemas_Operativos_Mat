# SistemaWeb · Gestión de Inventario

**Estudiante / Administradora:** Jessica Ortiz  
**Asignatura:** Sistemas Operativos  
**Ubicación en el repositorio:** `JessicaOrtiz/`

Sistema web desarrollado con **Python + Flask** y **SQLite** para administrar el inventario de productos. Incluye inicio de sesión para la administradora, CRUD completo de productos, categorías relacionadas, validaciones y una interfaz adaptable a celulares y computadoras.

## Funcionalidades

- Inicio de sesión del administrador con usuario y contraseña leídos de variables de entorno (`ADMIN_USER` y `ADMIN_PASSWORD`).
- CRUD completo de productos: crear, listar, buscar, filtrar, editar y eliminar.
- Dos tablas relacionadas: `categorias` y `productos` (clave foránea `categoria_id`).
- Resumen del inventario: total de productos, unidades en stock, productos con stock bajo y valor total.
- Alertas visuales de stock bajo y productos agotados.
- Validaciones en el servidor: campos obligatorios, longitudes, código único, precio y stock numéricos y no negativos, categoría válida.
- Mensajes de confirmación y error en cada operación.
- Protección CSRF en todos los formularios y sesiones firmadas.
- Ruta `/api/health` que responde `{"ok": true}`.
- Los datos se guardan en SQLite dentro de la carpeta definida por `DATA_DIR` y permanecen después de reiniciar.

## Estructura

Los archivos del proyecto están directamente dentro de la carpeta personal `JessicaOrtiz/`:

```text
JessicaOrtiz/
├── Imagenes/               # Carpeta personal existente
├── deploy/
│   ├── sistemaweb.service        # Unidad systemd
│   ├── nginx.conf                # Proxy inverso nginx
│   ├── sistemaweb.env.example    # Ejemplo de variables de entorno
│   └── sistemaweb-backup         # Respaldo de SQLite con cron
├── static/
│   ├── style.css
│   └── app.js
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── productos.html
│   ├── producto_form.html
│   └── error.html
├── .gitignore
├── app.py                  # Aplicación Flask (app = Flask(__name__))
├── requirements.txt        # Flask y Gunicorn
├── README.md               # Este archivo
└── Informe.md              # Informe personal existente
```

## Variables de entorno

| Variable | Obligatoria | Descripción |
|---|---|---|
| `DATA_DIR` | Recomendada | Carpeta donde se guarda `inventario.db`. Por defecto `./datos`. En el servidor use `/var/lib/sistemaweb`. |
| `ADMIN_USER` | Sí | Usuario del administrador. |
| `ADMIN_PASSWORD` | Sí | Contraseña del administrador. No está escrita en el código. |
| `SECRET_KEY` | Opcional | Clave para firmar sesiones. Si no se define, se crea una clave persistente en `DATA_DIR/.secret_key`. |

## Ejecución local

```bash
python3 -m venv venv
# Windows: venv\Scripts\activate
source venv/bin/activate
pip install -r requirements.txt

export DATA_DIR=./datos
export ADMIN_USER=admin
export ADMIN_PASSWORD=una_contrasena_segura
python app.py
```

Abrir `http://127.0.0.1:5000` e iniciar sesión con el usuario y la contraseña definidos.

Comprobar la ruta de salud:

```bash
curl http://127.0.0.1:5000/api/health
# {"ok": true}
```

## Despliegue en Ubuntu Server (systemd + Gunicorn + nginx)

```bash
# 1. Programas
sudo apt update
sudo apt install -y python3 python3-venv nginx sqlite3 ufw curl unzip

# 2. Usuario del servicio y carpetas
sudo useradd --system --home-dir /opt/sistemaweb --shell /usr/sbin/nologin sistemaweb
sudo mkdir -p /opt/sistemaweb /var/lib/sistemaweb /var/backups/sistemaweb
sudo chown -R sistemaweb:sistemaweb /var/lib/sistemaweb /var/backups/sistemaweb
sudo chmod 700 /var/lib/sistemaweb

# 3. Copiar el proyecto a /opt/sistemaweb (app.py, templates, static, requirements.txt, deploy)
sudo cp -r JessicaOrtiz/* /opt/sistemaweb/

# 4. Entorno virtual
cd /opt/sistemaweb
sudo python3 -m venv venv
sudo ./venv/bin/pip install -r requirements.txt
sudo chown -R root:sistemaweb /opt/sistemaweb
sudo chmod -R u=rwX,g=rX,o= /opt/sistemaweb

# 5. Variables de entorno (cambie la contraseña)
sudo cp /opt/sistemaweb/deploy/sistemaweb.env.example /etc/sistemaweb.env
sudo nano /etc/sistemaweb.env
sudo chown root:sistemaweb /etc/sistemaweb.env
sudo chmod 640 /etc/sistemaweb.env

# 6. Servicio systemd
sudo cp /opt/sistemaweb/deploy/sistemaweb.service /etc/systemd/system/sistemaweb.service
sudo systemctl daemon-reload
sudo systemctl enable --now sistemaweb
systemctl status sistemaweb
curl http://127.0.0.1:8000/api/health

# 7. nginx como proxy inverso
sudo cp /opt/sistemaweb/deploy/nginx.conf /etc/nginx/sites-available/sistemaweb
sudo ln -s /etc/nginx/sites-available/sistemaweb /etc/nginx/sites-enabled/sistemaweb
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl reload nginx

# 8. Firewall (permitir SSH antes de activar)
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw enable
sudo ufw status verbose

# 9. Copias de seguridad (cron)
sudo cp /opt/sistemaweb/deploy/sistemaweb-backup /usr/local/bin/sistemaweb-backup
sudo chmod +x /usr/local/bin/sistemaweb-backup
(sudo crontab -l 2>/dev/null; echo "0 2 * * * /usr/local/bin/sistemaweb-backup") | sudo crontab -
```

Luego abra `http://IP-DE-SU-VM` en el navegador. Los datos quedan en `/var/lib/sistemaweb/inventario.db` y se conservan después de reiniciar el servidor.

## Prueba rápida con Gunicorn

```bash
DATA_DIR=./datos ADMIN_USER=admin ADMIN_PASSWORD=una_contrasena_segura \
  venv/bin/gunicorn --workers 2 --bind 127.0.0.1:8000 app:app
```

## Notas de seguridad

- La contraseña del administrador no está en el código: se lee de `ADMIN_PASSWORD`.
- No suba el archivo `/etc/sistemaweb.env` ni la carpeta `datos/` al repositorio (ya están excluidos en `.gitignore`).
- Cambie `ADMIN_PASSWORD` por una contraseña segura en el servidor.
