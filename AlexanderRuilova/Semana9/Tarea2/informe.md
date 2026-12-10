# 1. Título

Práctica: subir mi sistema de inventario a un servidor Ubuntu

Estudiante: Wilmer Alexander Ruilova Merchan
Materia: Sistemas Operativos
Fecha: 10 de diciembre de 2026

## 2. Tiempo de duración

Me tomó más o menos 1 hora y 30 minutos entre el despliegue, las pruebas, los retos y la guía en HTML.

## 3. Fundamentos

Hasta ahora mis programas solo funcionaban en mi computadora. Desplegar es ponerlos en un servidor para poder entrar desde otro equipo usando el navegador.

El sistema que subí se llama Stockly y es un gestor de inventario hecho con Python, Flask y SQLite. Con él puedo agregar productos, editarlos, borrarlos y registrar compras y ventas. También avisa cuando queda poco de algo. La base de datos tiene dos tablas relacionadas: `products` y `movements`.

En el servidor no basta con ejecutar `app.py`, cada cosa tiene su trabajo:

- **gunicorn** es el que ejecuta la aplicación.
- **systemd** la prende cuando arranca el servidor y la vuelve a levantar si se cae.
- **nginx** está en la entrada: recibe las visitas en el puerto 80 y se las pasa a la aplicación.
- **ufw** es el firewall y cierra los puertos que no uso.

Además la aplicación tiene su propio usuario, para que no corra con más permisos de los que necesita, y la contraseña está en un archivo aparte y no dentro del código.

## 4. Conocimientos previos

- Comandos básicos de Linux y PowerShell.
- Qué es una IP y cómo conectarse por SSH.
- Usuarios, grupos y permisos.
- Cómo usar una máquina virtual en VirtualBox.

## 5. Objetivos a alcanzar

- Dejar mi sistema funcionando en Ubuntu Server.
- Que arranque solo, sin que yo tenga que ejecutarlo.
- Protegerlo con permisos y firewall.
- Tener copias de seguridad automáticas.
- Hacer una página con juegos que explique cómo se hizo.

## 6. Equipo necesario

Mi computadora con Windows 11, VirtualBox 7.2.20 y una máquina virtual con Ubuntu Server 26.04.1 en adaptador puente. La IP del servidor fue `192.168.20.29`. En el servidor usé Python 3.14, Flask, gunicorn 23.0.0, nginx 1.28.3, SQLite y ufw.

## 7. Material de apoyo

La guía de la práctica "Publica tu propio sistema en un servidor Ubuntu".

## 8. Procedimiento

Antes de empezar saqué una instantánea de la máquina virtual por si algo se dañaba. También tuve que apagar Apache, que me había quedado de una práctica anterior y estaba ocupando el puerto 80.

### Paso 1. Instalar los programas

```bash
sudo apt update
sudo apt install -y python3 python3-venv nginx sqlite3 ufw curl unzip
```

### Paso 2. Usuario, carpetas y permisos

Creé un usuario llamado `stockly` solo para la aplicación, y las carpetas para el programa, los datos y los respaldos.

```bash
sudo useradd --system --home-dir /opt/stockly --shell /usr/sbin/nologin stockly
sudo mkdir -p /opt/stockly /var/lib/stockly /var/backups/stockly
sudo chown -R stockly:stockly /var/lib/stockly /var/backups/stockly
sudo chmod 700 /var/lib/stockly
ls -ld /var/lib/stockly
```

<img src="capturas/03-permisos.png" width="800" alt="Permisos de la carpeta de datos">

Figura 1. La carpeta de datos es del usuario `stockly` y nadie más puede entrar.

**¿Por qué el usuario tiene `nologin`?** Porque nadie necesita iniciar sesión con él, solo sirve para correr la aplicación. Si alguien lograra atacar la app, no tendría una terminal.

**¿Qué significa `chmod 700`?** Que el dueño puede leer, escribir y entrar a la carpeta, y los demás no pueden hacer nada.

### Paso 3. Pasar el proyecto al servidor

Desde PowerShell copié el zip:

```powershell
scp stockly.zip alexander@192.168.20.29:~/
```

Y en el servidor lo descomprimí:

```bash
unzip stockly.zip
sudo cp -r stockly/* /opt/stockly/
```

### Paso 4. Entorno virtual

```bash
sudo python3 -m venv /opt/stockly/venv
sudo /opt/stockly/venv/bin/pip install -r /opt/stockly/requirements.txt
sudo chown -R root:stockly /opt/stockly
sudo chmod -R u=rwX,g=rX,o= /opt/stockly
```

### Paso 5. Crear el servicio

Guardé las variables (`DATA_DIR`, `ADMIN_USER`, `ADMIN_PASSWORD` y `SECRET_KEY`) en `/etc/stockly.env` y creé el archivo `/etc/systemd/system/stockly.service`.

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now stockly
curl http://127.0.0.1:8000/api/health
```

Aquí tuve un problema: el servicio no arrancaba. Revisando `journalctl` salía `No usable temporary directory found`. Resulta que la línea `ProtectSystem=strict` no dejaba a gunicorn crear sus archivos temporales. Lo arreglé agregando `PrivateTmp=true` en el archivo del servicio.

<img src="capturas/01-servicio.png" width="800" alt="Servicio stockly activo">

Figura 2. El servicio ya en active (running).

**¿Qué pasó con el PID al matar el proceso?** Lo maté con `sudo kill -9` y el servicio volvió solo, pero con otro número: pasó de 4427 a 4812.

**¿Qué línea explica eso?** `Restart=always`, que le dice a systemd que lo levante de nuevo.

### Paso 6. Configurar nginx

```bash
sudo ln -s /etc/nginx/sites-available/stockly /etc/nginx/sites-enabled/stockly
sudo rm /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl reload nginx
```

Después de esto ya pude abrir el sistema desde mi computadora escribiendo la IP del servidor.

<img src="capturas/05-navegador.png" width="800" alt="Stockly en el navegador">

Figura 3. Stockly abierto en el navegador, con mi usuario de administrador.

### Paso 7. Firewall

Primero se permite el 22, porque si no uno se queda sin acceso por SSH.

```bash
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw enable
sudo ufw status verbose
```

<img src="capturas/02-firewall.png" width="800" alt="Firewall activo">

Figura 4. Solo quedaron abiertos el 22 y el 80.

### Paso 8. Revisar los registros

Con estos comandos se ve quién entra a la página y qué está haciendo la aplicación:

```bash
sudo tail -f /var/log/nginx/access.log
journalctl -u stockly -f
```

### Paso 9. Copias de seguridad

Hice un script en `/usr/local/bin/stockly-backup` que copia la base de datos y borra las copias de más de 7 días. Lo probé a mano y luego lo programé para las 02:30 de cada día.

```bash
sudo -u stockly /usr/local/bin/stockly-backup
echo '30 2 * * * stockly /usr/local/bin/stockly-backup 2>&1 | logger -t stockly-backup' | sudo tee /etc/cron.d/stockly-backup
```

<img src="capturas/04-respaldo.png" width="800" alt="Copia de seguridad">

Figura 5. La copia creada y la tarea programada.

### Paso 10. Prueba final

Antes de reiniciar agregué un producto de prueba para ver si se mantenía.

```bash
sudo reboot
systemctl is-active stockly nginx
```

<img src="capturas/06-despues-del-reinicio.png" width="800" alt="Después del reinicio">

Figura 6. Después del reinicio todo volvió solo y el producto de prueba (`PRU-0007`) seguía ahí.

### Retos "rompe y arregla"

**Reto 1. Detener el servicio.** El navegador mostró error 502. nginx seguía vivo pero no tenía a quién pasarle la visita; en su `error.log` salía `Connection refused`. Se arregla con `sudo systemctl start stockly`.

**Reto 2. Quitar el permiso sobre los datos.** La aplicación ya no podía abrir la base de datos. En `journalctl -u stockly` aparecía `unable to open database file`. Lo solucioné devolviendo la carpeta con `chown stockly:stockly`, `chmod 700` y reiniciando.

**Reto 3. Escribir mal la configuración de nginx.** Quité un `;` y `sudo nginx -t` marcó error en la línea 3 (`invalid parameter "server_name"`). Volví a poner el `;` y recargué.

**Reto 4. Borrar la regla del puerto 80.** La página dejó de abrir desde mi computadora, aunque dentro del servidor sí respondía. Con `sudo ufw status` se veía que solo estaba el 22. Se arregla con `sudo ufw allow 80/tcp`.

### Guía interactiva en HTML

Para la segunda actividad le pedí a una inteligencia artificial que generara una página que explique el despliegue con juegos: [guia-despliegue-stockly.html](guia-despliegue-stockly.html). Se abre con doble clic, no necesita internet y la clave para entrar es `suda123`.

Quería que se viera diferente, así que la dejé con estilo de papel recortado y de Windows 2000. Funciona como un escritorio: se toca un icono, se abre esa parte en una ventana y se cierra con la X. También tiene un Clippy que explica qué hacer y da pistas en los juegos.

<img src="capturas/07-html-clave.png" width="800" alt="Pantalla de clave">

Figura 7. Lo primero que sale es la ventana que pide la clave.

<img src="capturas/08-html-inicio.png" width="800" alt="Escritorio de la guía">

Figura 8. El escritorio con los iconos y el Clippy.

<img src="capturas/09-html-etapas.png" width="800" alt="Ventana de las etapas">

Figura 9. La ventana de las 10 etapas, con los comandos de cada una.

<img src="capturas/10-html-juegos.png" width="800" alt="Juego de ordenar">

Figura 10. El juego de ordenar los pasos del despliegue.

Tiene cuatro juegos y en total son 21 puntos:

- **Ordena el despliegue:** hay que tocar los pasos en orden.
- **Quiz relámpago:** ocho preguntas sobre lo que se hizo.
- **Rompe y arregla:** sale una falla y hay que elegir cómo solucionarla.
- **Arma el permiso:** formar los permisos 700, 640 y 755.

## 9. Resultados

| Comprobación | Resultado |
|---|---|
| Servicio `stockly` | active (running) |
| Entrar desde la PC con la IP | Funciona |
| `/api/health` | `{"ok":true}` |
| Firewall | Activo, solo 22 y 80 |
| Carpeta de datos | `drwx------ stockly stockly` |
| Copia de seguridad | Creada y programada |
| Reinicio | Todo volvió solo y los datos siguen |
| Retos | Los 4 resueltos |
| Guía HTML | La clave y los 4 juegos funcionan |

**Conclusión:** pensaba que subir un sistema era solo copiar los archivos, pero hay que hacer bastante más para que quede bien. Lo que más me sirvió fue aprender a leer `journalctl`, porque ahí salió la causa del error que tuve con el servicio.

## 10. Bibliografía

- Pallets. (s. f.). *Deploying to production*. https://flask.palletsprojects.com/en/stable/deploying/
- Gunicorn. (s. f.). *Deploying Gunicorn*. https://docs.gunicorn.org/en/stable/deploy.html
- nginx. (s. f.). *NGINX reverse proxy*. https://docs.nginx.com/nginx/admin-guide/web-server/reverse-proxy/
- Canonical Ltd. (s. f.). *Firewall*. https://documentation.ubuntu.com/server/how-to/security/firewalls/
- freedesktop.org. (s. f.). *systemd.service*. https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html
