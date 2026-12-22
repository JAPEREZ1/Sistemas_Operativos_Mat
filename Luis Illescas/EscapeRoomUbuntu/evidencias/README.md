# Evidencias del despliegue

Luis Anthony Illescas Montalván · Sistemas Operativos · Comprobaciones del 17 y 18 de diciembre de 2026.

- `01-systemd.png`: servicio tuxito-escape activo y habilitado para arrancar automáticamente.
- `02-ufw.png`: firewall activo con SSH y HTTP.
- `03-pruebas-ubuntu.png`: ocho pruebas aprobadas dentro de Ubuntu, incluidos diez jugadores concurrentes.
- `04-juego-en-red.jpg`: partida abierta desde Windows en http://192.168.1.2; la primera sala quedó guardada después de recargar.

Las capturas conservan las direcciones y fechas de las pruebas del 17 y 18 de diciembre. La red privada de VirtualBox utiliza 192.168.56.10/24 en la segunda tarjeta solo anfitrión. El adaptador principal se mantiene en modo puente.

## Comprobación de acceso · 22 de diciembre

Desde Chrome en Windows abrí el juego en http://192.168.100.242/ por el adaptador puente. Se mostró la pantalla de Tuxito con el acceso a las cinco salas y el enlace al panel del profesor. Esa dirección corresponde a la asignación DHCP de la red de esta comprobación.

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


## Prueba anterior de IP fija en casa · 17 de diciembre

Guardé la configuración anterior en /home/luis/netplan-respaldo-tuxito-ip y añadí /etc/netplan/90-tuxito-static.yaml con permiso 600. Conservé 192.168.1.2/24, que era la dirección asignada a esta VM, y la puerta de enlace 192.168.1.1.

Netplan generate validó el archivo. Apliqué netplan try, abrí de nuevo el juego desde Windows y confirmé la configuración. Netplan get mostró dhcp4: false y la dirección fija; ip -4 a mostró valid_lft forever y preferred_lft forever.

Esta configuración de casa fue desactivada el 18 de diciembre. No se modificó el router Nokia; se sustituyó ese acceso por la red privada descrita al final.

![IP fija en Netplan y dirección permanente](https://github.com/user-attachments/assets/ece8f564-85a3-4aad-b724-b650929331f2)


## Reinicio anterior con la IP de casa

El reinicio terminó correctamente y Ubuntu volvió a la pantalla de inicio de sesión. Sin entrar a la consola ni ejecutar la aplicación, abrí el juego desde Windows en la misma dirección http://192.168.1.2. El apodo anterior UbuntuNuevosLuis seguía registrado.

Después creé EntregaLuisFinal, superé CPU Express y recargué. Se conservaron 1 de 5 salas y 1000 puntos.

### Ubuntu después del reinicio

![Comprobación final después del reinicio](https://github.com/user-attachments/assets/3aa1842b-2ee0-4db8-b2e1-3a2c8d770b24)


### Juego funcionando y partida conservada al recargar

![Comprobación final después del reinicio](https://github.com/user-attachments/assets/cab86a36-e513-450f-984b-d1c0c15e0540)


## Configuración de la red privada · 18 de diciembre, instituto

El adaptador 1 conserva el puente y obtiene 192.168.21.133/23 por DHCP. El adaptador 2 es solo anfitrión, con 192.168.56.10/24 fija en enp0s8. Windows usa 192.168.56.1/24. El DHCP de VirtualBox reparte de 192.168.56.101 a 192.168.56.254, por lo que la IP elegida queda fuera. ARP no detectó otro equipo usando .10. Netplan validó el archivo, confirmé netplan try después de abrir el juego y la IP mostró duración permanente. Ambos servicios estaban activos.

La partida DemoInstitutoLuis superó CPU Express con 1000 puntos. Después programé un reinicio con sudo shutdown -r +1 y cerré el teclado software. Ubuntu volvió a su consola y el juego respondió en la misma IP sin iniciar manualmente el servicio. El apodo siguió registrado, pero la sesión del navegador no se recuperó; esa primera prueba no recuperó la sesión. Se corrigió el reloj y se repitió la comprobación con éxito, como se muestra al final.

La dirección 192.168.56.10 corresponde a la conexión privada entre Windows y Ubuntu. Para entrar por el Wi-Fi se utiliza la dirección del adaptador puente de la red en la que esté conectado el servidor.

### IP fija permanente y servicios activos
![IP fija y servicios activos en Ubuntu](https://github.com/user-attachments/assets/3c745233-5524-41f5-9edb-27460f1c6d4f)


### Ubuntu tras reiniciar con la nueva IP

![Ubuntu después del reinicio](https://github.com/user-attachments/assets/60822833-62ff-4df7-ae61-8ff7e098e2eb)


## Corrección del reloj y comprobación de sesión

El 18 de diciembre detecté unos 12 minutos de atraso en Ubuntu con NTP inactivo. Ajusté la hora UTC tomando como referencia el reloj de Windows y la guardé con `sudo hwclock --systohc --utc`. `timedatectl` mostró la hora corregida en el sistema y en el RTC. La red y ambos servicios seguían activos. La partida nueva RelojFinalLuis conservó la primera sala y 1000 puntos al recargar.

### Reloj corregido, red y servicios

![Reloj corregido, red privada y servicios activos](https://github.com/user-attachments/assets/74aed013-f9fa-4ede-b62c-41beea3fbf24)


### Partida conservada después del reinicio final

Después de corregir la hora y guardarla en el RTC, reinicié Ubuntu otra vez. Sin entrar a la consola ni iniciar manualmente la aplicación, recargué http://192.168.56.10/ en el mismo navegador. La partida RelojFinalLuis conservó CPU Express completada, 1000 puntos y el reloj en marcha (37:30). Quedó comprobado el arranque automático con la IP fija y la recuperación de la sesión después de este reinicio.

![Partida conservada tras el reinicio final](https://github.com/user-attachments/assets/83acbff7-6b1e-458e-a413-9003462ca222)
