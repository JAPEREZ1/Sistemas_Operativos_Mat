# Semana 8 · Práctica de Ubuntu Server

## Conexión desde PowerShell

`ssh usuario@IP` abre una sesión en la máquina virtual. Sustituye `usuario` e `IP` por los datos de la VM.

## Comandos de comprobación

| Comando | Información que muestra |
| --- | --- |
| `whoami` | Usuario de la sesión |
| `hostname -I` | Direcciones IP de la máquina |
| `lsb_release -a` | Distribución y versión de Ubuntu |
| `free -h` | Uso de la memoria |
| `df -h` | Espacio usado y disponible en los sistemas de archivos |

## Evidencia

Conexión desde PowerShell a la VM Ubuntu Server mediante el puerto local 22471, redirigido al puerto SSH 22 de la VM.

![Salida de los cinco comandos ejecutados por SSH](Imagenes/sesion-ssh.png)

Transcripción de la salida obtenida por SSH:

~~~text
$ whoami
alexis

$ hostname -I
10.0.2.15 

$ lsb_release -a
Distributor ID:	Ubuntu
Description:	Ubuntu 24.04.5 LTS
Release:	24.04
Codename:	noble

$ free -h
               total        used        free      shared  buff/cache   available
Mem:           1.9Gi       304Mi       1.5Gi       1.3Mi       250Mi       1.6Gi
Swap:             0B          0B          0B

$ df -h
Filesystem      Size  Used Avail Use% Mounted on
tmpfs           197M  976K  196M   1% /run
/dev/sda1        19G  2.2G   17G  12% /
tmpfs           984M     0  984M   0% /dev/shm
tmpfs           5.0M     0  5.0M   0% /run/lock
/dev/sda16      881M  117M  703M  15% /boot
/dev/sda15      105M  6.2M   99M   6% /boot/efi
tmpfs           197M   12K  197M   1% /run/user/1000

~~~


Instantánea guardada en VirtualBox: CAP1.
