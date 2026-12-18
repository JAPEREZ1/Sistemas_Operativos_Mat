# Despliegue de Tuxito Escape en Ubuntu Server

**Luis Anthony Illescas Montalván · Sistemas Operativos**

El juego está instalado en Ubuntu Server. La dirección fija actual para presentar desde esta laptop es **http://192.168.56.10/**, mediante la segunda tarjeta de VirtualBox, solo anfitrión. El adaptador puente sigue disponible con DHCP. Las capturas distinguen esta configuración del 18 de diciembre de las pruebas anteriores en casa.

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

## 2. IP fija actual para presentar en esta laptop

En VirtualBox conservé el adaptador 1 en puente y añadí el adaptador 2 como **Adaptador solo anfitrión**, con `VirtualBox Host-Only Ethernet Adapter`. La laptop tiene `192.168.56.1/24`. En Windows comprobé el DHCP de esa red:

```powershell
& 'C:\Program Files\Oracle\VirtualBox\VBoxManage.exe' list dhcpservers
```

El servidor DHCP es `192.168.56.100` y su rango es `192.168.56.101–192.168.56.254`. Elegí `192.168.56.10`, fuera del rango. En Ubuntu la segunda tarjeta es `enp0s8`. Primero comprobé que no respondiera otra máquina y guardé el respaldo:

```bash
sudo cp -a /etc/netplan /home/luis/netplan-respaldo-local
sudo arping -D -I enp0s8 -c 3 192.168.56.10
sudo cat /etc/netplan/00-installer-config.yaml
sudo mv /etc/netplan/90-tuxito-static.yaml /etc/netplan/90-tuxito-static.yaml.casa
sudo tee /etc/netplan/99-tuxito-local.yaml
```

ARP no recibió respuestas. El archivo original `00-installer-config.yaml` ya tenía `dhcp4: true` y `dhcp6: true` para `enp0s3`; al desactivar la configuración antigua de casa, el puente volvió a DHCP. En `tee` escribí lo siguiente y terminé con Ctrl+D:

```yaml
network:
  version: 2
  ethernets:
    enp0s8:
      dhcp4: false
      dhcp6: false
      addresses:
        - 192.168.56.10/24
      optional: true
```

Esta tarjeta privada no lleva puerta de enlace ni DNS. La conexión puente conserva la salida a Internet.

```bash
sudo chmod 600 /etc/netplan/99-tuxito-local.yaml
sudo netplan generate
sudo netplan try --timeout 90
ip -br a
ip -4 a show enp0s8
systemctl is-active tuxito-escape nginx
```

Abrí `http://192.168.56.10/` desde Windows durante la prueba y confirmé con Enter. La IP mostró `valid_lft forever` y los servicios estaban activos. El puente obtuvo `192.168.21.133/23` por DHCP en el instituto.

**Alcance:** la IP fija privada permite jugar desde la propia laptop sin conocer la clave del router. El enunciado pide puente para acceso desde otros equipos; ese adaptador se mantiene, pero una IP fija de la red del instituto requiere sus datos autorizados. No se ha comprobado acceso desde otra computadora del instituto. La configuración antigua `192.168.1.2` ya no está activa.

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

## Pruebas anteriores en casa · 17 de diciembre

- El servicio `tuxito-escape` y Nginx mostraron `active`. El juego respondió en `http://192.168.1.2` por el puerto 80.
- UFW mostró estado activo y reglas de SSH y HTTP.
- Después de reemplazar los cinco juegos, actualicé el código con `git pull` y ejecuté otra vez `sudo SKIP_PACKAGES=1 bash deploy/deploy.sh`.
- Las diez pruebas de la actualización se ejecutaron con el Python del entorno virtual de producción y finalizaron con `OK`, incluida la simulación de diez jugadores concurrentes.
- Desde Windows abrí el nuevo tren CPU, superé la sala y recargué: la partida `UbuntuNuevosLuis` conservó una sala completada y 1000 puntos.
- La partida `PruebaServidorLuis` conservó la primera sala completada al recargar desde Windows.
- Netplan combina el archivo original con `90-tuxito-static.yaml`: IPv4 fija `192.168.1.2/24`, `dhcp4: false` y la configuración IPv6 anterior conservada. Esta configuración de casa fue sustituida el 18 de diciembre por la red privada descrita arriba.
- Se guardó la fecha corregida en el reloj de la VM con `sudo hwclock --systohc --utc`.
- El primer reinicio esperó una actualización automática y VirtualBox presentó un error de memoria. Después de cerrar el error y volver a arrancar la misma VM, el juego inició automáticamente sin entrar a la consola. Conservó la sala completada, los 1000 puntos y el vencimiento de la partida.

[Ver las capturas reales del despliegue y los juegos nuevos](evidencias/README.md).

## Datos conservados después del nuevo arranque

La partida de prueba mantuvo 1 de 5 salas y 1000 puntos. Como la espera superó sus 40 minutos, el servidor la mostró vencida sin perder el resultado.

![Datos conservados después del arranque](https://github.com/user-attachments/assets/cc4303ae-cd04-4224-b8f9-ab5d21df00bc)


## Reinicio anterior con la IP de casa

Una actualización automática llevaba tiempo bloqueada en una descarga HTTP. Se solicitó detener el proceso de actualización y se terminó su descargador; no estaba ejecutando dpkg. `systemctl list-jobs` quedó sin trabajos y `sudo dpkg --audit` no mostró incidencias. No se desactivó el temporizador de actualizaciones.

El reinicio se programó con `sudo shutdown -r +1`. Cerré el teclado virtual de VirtualBox antes de que comenzara. Ubuntu volvió a su pantalla de inicio de sesión sin el error anterior de VirtualBox. Desde Windows abrí `http://192.168.1.2`: el juego respondió sin iniciar manualmente el servicio. El apodo UbuntuNuevosLuis seguía registrado.

Para comprobar una partida nueva, entré como EntregaLuisFinal, superé el tren CPU y recargué la página: conservó una sala y 1000 puntos. Las capturas están en [evidencias/README.md](evidencias/README.md).


## Comprobación final del 18 de diciembre

El primer arranque con la red privada respondió en la IP fija y conservó el apodo, pero el navegador perdió su sesión. Al revisar `date -u` y `timedatectl` detecté unos 12 minutos de atraso, con NTP inactivo. Ajusté la hora UTC tomando como referencia el reloj de Windows y ejecuté:

```bash
sudo hwclock --systohc --utc
timedatectl
ip -br a
systemctl is-active tuxito-escape nginx
sudo shutdown -r +1
```

La hora UTC del sistema y del RTC quedó corregida. La sincronización automática NTP sigue inactiva; esta prueba utiliza la hora guardada en la VM. Cerré el teclado software antes del reinicio.

Después de corregir la hora y guardarla en el RTC, reinicié Ubuntu otra vez. Sin entrar a la consola ni iniciar manualmente la aplicación, recargué http://192.168.56.10/ en el mismo navegador. La partida RelojFinalLuis conservó CPU Express completada, 1000 puntos y el reloj en marcha (37:30). Quedó comprobado el arranque automático con la IP fija y la recuperación de la sesión después de este reinicio.

No se ha comprobado el acceso desde otra computadora del instituto. La IP fija 192.168.56.10 pertenece a la red privada de la laptop; el adaptador puente se conserva con DHCP.
