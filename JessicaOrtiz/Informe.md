# Informe de práctica: Ubuntu Server

**Estudiante:** Jessica Ortiz  
**Asignatura:** Sistemas Operativos

## 1. Introducción

En esta práctica trabajé con Ubuntu Server para conocer su funcionamiento y aprender a utilizar algunos comandos desde la terminal. También revisé aspectos básicos relacionados con la administración de servidores.

## 2. Reconocimiento del sistema

Primero revisé la información del equipo utilizando algunos comandos de Linux:

- `hostnamectl`: muestra información del sistema.
- `ip a`: permite consultar las direcciones IP.
- `free -h`: muestra la memoria RAM disponible.
- `df -h`: permite revisar el espacio de almacenamiento.

## 3. Actualización e instalación de servicios

Se revisó cómo actualizar los paquetes del sistema mediante los siguientes comandos:

```bash
sudo apt update
sudo apt upgrade
```

También se conoció la instalación de Apache, un servicio que permite alojar páginas web:

```bash
sudo apt install apache2
```

## 4. Usuarios y permisos

Se revisó cómo consultar los directorios de los usuarios y modificar los permisos de los archivos.

Algunos comandos utilizados fueron:

```bash
ls /home
chmod 600 nombre_archivo
```

## 5. Proceso de arranque

También se estudiaron algunos elementos importantes del inicio del sistema:

- **POST:** comprueba el hardware del equipo.
- **GRUB:** permite seleccionar el sistema operativo.
- **Kernel:** administra los recursos del sistema.

## 6. Conclusión

Esta práctica me permitió conocer mejor Ubuntu Server y aprender a utilizar diferentes comandos desde la terminal. Además, comprendí algunos aspectos básicos de la administración de servidores, usuarios y permisos.

Fue una actividad útil para familiarizarme con Linux y entender mejor su funcionamiento.
