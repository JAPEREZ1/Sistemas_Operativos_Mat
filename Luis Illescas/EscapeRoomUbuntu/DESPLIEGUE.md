# Despliegue de Tuxito Escape en Ubuntu Server

**Luis Anthony Illescas Montalván · Sistemas Operativos**

El juego se instaló y se comprobó en Ubuntu Server. Las capturas reales están en [evidencias/README.md](evidencias/README.md). Después de recuperar un error de VirtualBox, se comprobó el arranque automático y la persistencia de la partida. Falta la IP fija autorizada o una reserva DHCP.

## 1. Revisar Ubuntu y la red

En la consola de Ubuntu Server:

```bash
lsb_release -ds
ip -br a
ip route
hostname -I
```

Debe ser Ubuntu Server 22.04 LTS o posterior. La VM debe usar adaptador puente para que otros equipos de la red puedan entrar.

La dirección observada durante la preparación fue `192.168.1.2`. Ese dato no demuestra por sí solo que la IP sea fija; hay que revisar Netplan o la reserva DHCP y comprobarla después de reiniciar.

## 2. Configurar la IP fija con los datos reales

Antes de cambiar la red, anota interfaz, máscara, gateway y una dirección libre autorizada. No elijas una IP al azar ni copies la del ejemplo del docente.

```bash
ls /etc/netplan/
sudo cp -a /etc/netplan "$HOME/netplan-respaldo-tuxito"
sudo nano /etc/netplan/00-installer-config.yaml
```

Usa el nombre de archivo que exista realmente. El esquema, reemplazando sus tres valores, es:

```yaml
network:
  version: 2
  ethernets:
    INTERFAZ_REAL:
      dhcp4: false
      addresses:
        - IP_LIBRE_CON_PREFIJO
      routes:
        - to: default
          via: GATEWAY_REAL
      nameservers:
        addresses: [1.1.1.1, 8.8.8.8]
```

Si el archivo es `50-cloud-init.yaml`, evita que cloud-init regenere la red:

```bash
echo 'network: {config: disabled}' | sudo tee /etc/cloud/cloud.cfg.d/99-disable-network-config.cfg
sudo netplan try
ip -br a
ip route
```

Hazlo en la consola de la VM. Confirma con Enter solo si la red funciona. `netplan try` revierte el cambio si no se confirma.

## 3. Copiar el proyecto y desplegar

Descargué solo la carpeta del juego en el usuario `luis`:

```bash
git clone --filter=blob:none --sparse --depth 1 --branch luis-tuxito-escape-room https://github.com/Verstom/Sistemas_Operativos_Mat.git tuxito-live
git -C tuxito-live sparse-checkout set "Luis Illescas/EscapeRoomUbuntu"
cd "$HOME/tuxito-live/Luis Illescas/EscapeRoomUbuntu"
bash -n deploy/deploy.sh
sudo SKIP_PACKAGES=1 bash deploy/deploy.sh
```

Durante la instalación, APT indicó que los repositorios todavía no eran válidos porque la fecha de la VM estaba atrasada. Revisé `timedatectl` y `chronyc tracking`. Como la sincronización seguía dejando una fecha anterior, desactivé temporalmente NTP y ajusté el reloj a la fecha UTC real de la práctica. Después APT aceptó los repositorios y continuó la descarga. La sincronización automática queda pendiente de revisar con una fuente que entregue la fecha correcta.

En esta VM las herramientas necesarias ya estaban instaladas y una actualización automática ocupaba APT. Usé `SKIP_PACKAGES=1`; el script comprueba las dependencias antes de continuar. En una instalación nueva se ejecuta sin esa opción para instalar los paquetes.

El script crea el usuario de servicio, copia el proyecto a `/opt/tuxito-escape`, prepara el entorno virtual y pide la clave del panel sin mostrarla. Crea `/etc/tuxito-escape.env` como root con permiso `600` y genera una clave de sesión aleatoria.

La aplicación usa por defecto el puerto interno `127.0.0.1:8000`. Si ya lo utiliza el gestor de tareas de la práctica anterior, el instalador elige `127.0.0.1:8010` cuando está libre. Ambos son internos: los jugadores siempre entran por `http://IP`, puerto 80.

El instalador respalda los sitios que estaban habilitados en Nginx y deja este juego en la dirección principal. Los archivos de la aplicación anterior y su base de datos no se borran. Si la nueva configuración de Nginx no pasa la comprobación, se restauran los enlaces anteriores.

## 4. Comandos que ejecuta el instalador, en orden

```bash
sudo apt-get update
sudo apt-get install -y nginx ufw sqlite3 curl openssl python3 python3-venv
sudo useradd --system --no-create-home --shell /usr/sbin/nologin tuxito-escape
sudo mkdir -p /opt/tuxito-escape
sudo python3 -m venv /opt/tuxito-escape/venv
sudo /opt/tuxito-escape/venv/bin/pip install -r /opt/tuxito-escape/requirements.txt
sudo chmod 600 /etc/tuxito-escape.env
sudo systemctl daemon-reload
sudo systemctl enable --now tuxito-escape
sudo systemctl restart tuxito-escape
sudo nginx -t
sudo systemctl enable nginx
sudo systemctl restart nginx
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw --force enable
```

La copia de archivos, creación de configuración y respaldo de Nginx están escritos completos en `deploy/deploy.sh`. No ejecutes `useradd` otra vez si el usuario ya existe; el instalador lo comprueba.

El servicio usa `User=tuxito-escape`, `EnvironmentFile=/etc/tuxito-escape.env`, `StateDirectory=tuxito-escape`, `Restart=always`, `NoNewPrivileges=true` y `PrivateTmp=true`. systemd prepara `/var/lib/tuxito-escape` con permiso `700`. El archivo SQLite queda en esa carpeta, separado del código.

## 5. Verificar y tomar las capturas reales

```bash
systemctl status tuxito-escape --no-pager
sudo ufw status
systemctl is-enabled tuxito-escape nginx
curl http://127.0.0.1/api/health
sudo stat -c '%a %U:%G %n' /etc/tuxito-escape.env /var/lib/tuxito-escape
```

Captura la salida de `systemctl status` y `ufw status`, como pide el enunciado. El servicio debe indicar `active (running)` y el firewall debe estar activo permitiendo solo SSH y HTTP. Si quedaron reglas de otras prácticas, revísalas antes de dar por terminada esa comprobación.

Puedes recopilar las salidas adicionales sin mostrar secretos:

```bash
bash deploy/evidence.sh
```

Desde otro equipo o celular de la misma red, abre `http://IP_DEL_UBUNTU`, entra con un apodo y supera al menos una sala. Recarga para comprobar que el avance continúa. En `http://IP_DEL_UBUNTU/admin`, entra con la clave elegida y descarga el CSV.

## 6. Prueba después del reinicio

```bash
sudo reboot
```

Después del arranque, abre otra vez el juego desde el otro equipo sin iniciar manualmente la aplicación. Comprueba la misma IP, el mismo avance y el ranking. En Ubuntu:

```bash
hostname -I
uptime -s
systemctl is-active tuxito-escape nginx
```

Solo después de estas comprobaciones se considera completado el despliegue. Borra las partidas de prueba desde el panel antes de la revisión en vivo.

## Mantenimiento

```bash
sudo systemctl restart tuxito-escape
sudo journalctl -u tuxito-escape -n 50 --no-pager
sudo tail -n 30 /var/log/nginx/error.log
sudo nano /etc/tuxito-escape.env
```

Para cambiar duración o claves, edita el archivo de entorno y reinicia el servicio. Cambiar `SECRET_KEY` invalida las sesiones de los navegadores; mantén esa clave durante las partidas.

Respaldo consistente de SQLite:

```bash
sudo sqlite3 /var/lib/tuxito-escape/juego.db ".backup '/var/backups/tuxito-escape/juego-respaldo.db'"
```

La actualización del código con el instalador conserva la base de datos y el archivo de entorno existentes.

## Resultado observado el 17 de diciembre

- El servicio `tuxito-escape` y Nginx mostraron `active`. El juego respondió en `http://192.168.1.2` por el puerto 80.
- UFW mostró estado activo y reglas de SSH y HTTP.
- Después de reemplazar los cinco juegos, actualicé el código con `git pull` y ejecuté otra vez `sudo SKIP_PACKAGES=1 bash deploy/deploy.sh`.
- Las diez pruebas de la actualización se ejecutaron con el Python del entorno virtual de producción y finalizaron con `OK`, incluida la simulación de diez jugadores concurrentes.
- Desde Windows abrí el nuevo tren CPU, superé la sala y recargué: la partida `UbuntuNuevosLuis` conservó una sala completada y 1000 puntos.
- La partida `PruebaServidorLuis` conservó la primera sala completada al recargar desde Windows.
- Netplan mantiene `dhcp4: true` y `dhcp6: true` en `00-installer-config.yaml`; falta una IP autorizada fuera del rango DHCP o una reserva en el router.
- Se guardó la fecha corregida en el reloj de la VM con `sudo hwclock --systohc --utc`.
- El primer reinicio esperó una actualización automática y VirtualBox presentó un error de memoria. Después de cerrar el error y volver a arrancar la misma VM, el juego inició automáticamente sin entrar a la consola. Conservó la sala completada, los 1000 puntos y el vencimiento de la partida.

[Ver las capturas reales del despliegue y los juegos nuevos](evidencias/README.md).

## Datos conservados después del nuevo arranque

La partida de prueba mantuvo 1 de 5 salas y 1000 puntos. Como la espera superó sus 40 minutos, el servidor la mostró vencida sin perder el resultado.

![Datos conservados después del arranque](https://github.com/user-attachments/assets/cc4303ae-cd04-4224-b8f9-ab5d21df00bc)
