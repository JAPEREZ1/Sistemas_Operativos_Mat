# Evidencias del despliegue

Luis Anthony Illescas Montalván · Sistemas Operativos · 17 de diciembre de 2026.

- `01-systemd.png`: servicio tuxito-escape activo y habilitado para arrancar automáticamente.
- `02-ufw.png`: firewall activo con SSH y HTTP.
- `03-pruebas-ubuntu.png`: ocho pruebas aprobadas dentro de Ubuntu, incluidos diez jugadores concurrentes.
- `04-juego-en-red.jpg`: partida abierta desde Windows en http://192.168.1.2; la primera sala quedó guardada después de recargar.

Las capturas corresponden al servidor real de la práctica. La IP actual todavía proviene de DHCP; falta una dirección autorizada fuera del rango del router o una reserva DHCP.

## Servicio activo

![Servicio systemd activo](https://github.com/user-attachments/assets/fb3233d9-1cb2-4b1c-be6d-4d5dfbef7f95)


## Firewall activo

![Firewall SSH y HTTP](https://github.com/user-attachments/assets/7cb91a9f-af8f-43e0-a82a-29398f4b6d06)


## Ocho pruebas en Ubuntu

![Ocho pruebas aprobadas en Ubuntu](https://github.com/user-attachments/assets/881f7029-c1d4-40e8-8452-bc5b8dd878fc)


## Juego desde Windows en la red

![Juego desde Windows en la red](https://github.com/user-attachments/assets/3c9c5b4c-b9f8-410b-b57b-f6b3f395d87b)


## Cinco juegos nuevos: comprobación local

Reemplacé todos los retos anteriores. Completé las cinco salas en el navegador con 1000 puntos, cero errores y cero pistas. Pasaron diez pruebas locales, incluida la simulación de diez jugadores simultáneos. Estas capturas son de la revisión local; las anteriores muestran el despliegue en Ubuntu.

### Tren de procesos SJF

![Tablero nuevo de Tuxito](https://github.com/user-attachments/assets/5cad1b48-ba17-4b9e-a1ea-a26cbc551451)


### Liberación de recursos bloqueados

![Tablero nuevo de Tuxito](https://github.com/user-attachments/assets/a7442d7f-899a-4d39-aa28-0bf994038e5c)


## Actualización comprobada en Ubuntu Server

Actualicé el código desde GitHub y volví a ejecutar el instalador. El servicio y Nginx quedaron activos, la salud respondió correctamente y el firewall conservó SSH y HTTP. Las diez pruebas de los juegos nuevos finalizaron con OK dentro de Ubuntu, incluida la simulación de diez jugadores concurrentes.

Desde Windows abrí el nuevo tren CPU en http://192.168.1.2, superé la primera sala y recargué. La partida UbuntuNuevosLuis conservó 1 de 5 salas y 1000 puntos.

### Juegos nuevos servidos por Ubuntu

![Comprobación real de Ubuntu](https://github.com/user-attachments/assets/fadbe296-964d-46b0-bd88-c583694db72c)


### Diez pruebas de la versión nueva en Ubuntu

![Comprobación real de Ubuntu](https://github.com/user-attachments/assets/f384b39a-493b-48cd-8f5c-11e86deb5c4a)


## IP fija mediante Netplan

Guardé la configuración anterior en /home/luis/netplan-respaldo-tuxito-ip y añadí /etc/netplan/90-tuxito-static.yaml con permiso 600. Conservé 192.168.1.2/24, que era la dirección asignada a esta VM, y la puerta de enlace 192.168.1.1.

Netplan generate validó el archivo. Apliqué netplan try, abrí de nuevo el juego desde Windows y confirmé la configuración. Netplan get mostró dhcp4: false y la dirección fija; ip -4 a mostró valid_lft forever y preferred_lft forever.

No se modificó el router Nokia. El rango DHCP no pudo comprobarse: queda pendiente confirmar que esta dirección se excluya de sus asignaciones o reservarla en el router. Al llevar la VM al instituto, se revisará la dirección y la puerta de enlace de esa otra red.

![IP fija en Netplan y dirección permanente](https://github.com/user-attachments/assets/ece8f564-85a3-4aad-b724-b650929331f2)


## Reinicio final con la IP fija

El reinicio terminó correctamente y Ubuntu volvió a la pantalla de inicio de sesión. Sin entrar a la consola ni ejecutar la aplicación, abrí el juego desde Windows en la misma dirección http://192.168.1.2. El apodo anterior UbuntuNuevosLuis seguía registrado.

Después creé EntregaLuisFinal, superé CPU Express y recargué. Se conservaron 1 de 5 salas y 1000 puntos.

### Ubuntu después del reinicio

![Comprobación final después del reinicio](https://github.com/user-attachments/assets/3aa1842b-2ee0-4db8-b2e1-3a2c8d770b24)


### Juego funcionando y partida conservada al recargar

![Comprobación final después del reinicio](https://github.com/user-attachments/assets/cab86a36-e513-450f-984b-d1c0c15e0540)
