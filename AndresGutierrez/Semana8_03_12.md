# Semana 8 - Conexión SSH a Ubuntu Server desde PowerShell

**Estudiante:** Andrés Gutiérrez | **Asignatura:** Sistemas Operativos | **Docente:** Ing. Joaquín Pérez | **Fecha:** 03/12/2026

## 1. Instantánea en VirtualBox (CAP1)

Antes de trabajar con la conexión remota tomé una instantánea de la máquina virtual **Ubuntu Server 26.04** y la llamé **CAP1**. Así puedo volver a este punto si algo falla.

![Instantánea CAP1 en VirtualBox](Imagenes/cap1_instantanea.png)

## 2. Conexión SSH desde PowerShell

La red de la máquina virtual está en modo **adaptador puente**, por lo que recibe una IP de mi red local (192.168.18.225). El servicio OpenSSH ya estaba instalado en la VM (`sudo apt install openssh-server`). Desde PowerShell en Windows me conecté con:

```powershell
ssh labadmin@192.168.18.225
```

## 3. Comandos de verificación ejecutados

| Comando | Información que muestra |
| --- | --- |
| `whoami` | Usuario con el que se inició la sesión |
| `hostname -I` | Direcciones IP de la máquina virtual |
| `lsb_release -a` | Distribución y versión de Ubuntu |
| `free -h` | Memoria RAM total, usada y libre |
| `df -h` | Espacio en disco de los sistemas de archivos |

## 4. Evidencia de ejecución

![Ejecución de comandos vía SSH desde PowerShell](Imagenes/cap2_ssh_comandos.png)

Salida obtenida por SSH:

```text
$ whoami
labadmin

$ hostname -I
192.168.18.225 172.17.0.1 172.18.0.1 

$ lsb_release -a
Distributor ID:	Ubuntu
Description:	Ubuntu 26.04.1 LTS
Release:	26.04
Codename:	resolute

$ free -h
               total        used        free      shared  buff/cache   available
Mem:           1.6Gi       731Mi       218Mi       1.6Mi       841Mi       910Mi
Swap:             0B          0B          0B

$ df -h
Filesystem      Size  Used Avail Use% Mounted on
tmpfs           329M  1.3M  328M   1% /run
/dev/sda2        30G  9.7G   19G  35% /
tmpfs           822M     0  822M   0% /dev/shm
none            1.0M     0  1.0M   0% /run/credentials/systemd-journald.service
tmpfs           822M     0  822M   0% /tmp
none            1.0M     0  1.0M   0% /run/credentials/systemd-resolved.service
none            1.0M     0  1.0M   0% /run/credentials/systemd-networkd.service
none            1.0M     0  1.0M   0% /run/credentials/getty@tty1.service
tmpfs           165M   48K  165M   1% /run/user/1000
```