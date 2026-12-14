# Informe: comandos básicos de Linux y fundamentos de redes

**Estudiante:** TelmoTinitana  
**Fecha de elaboración:** 14 de diciembre de 2026  
**Tema:** uso de la terminal de Linux, direccionamiento IPv4 y diagnóstico básico de red.

## 1. Objetivo

Comprender los comandos básicos para desplazarse y consultar información en Linux, interpretar la configuración de una red y reconocer las funciones de la dirección IP, la máscara, la puerta de enlace y el DNS. La guía HTML complementa la explicación con ejercicios interactivos que simulan situaciones sin modificar el equipo.

## 2. Comandos básicos de Linux

En Linux, una ruta absoluta comienza en `/`, mientras que una ruta relativa parte de la ubicación actual. El símbolo `~` representa el directorio personal y `..` el directorio superior. Los nombres distinguen entre mayúsculas y minúsculas.

| Comando | Función |
| --- | --- |
| `pwd` | Muestra el directorio de trabajo actual. |
| `whoami` | Muestra el usuario de la sesión. |
| `hostname` | Muestra el nombre del equipo. |
| `cd /var/log` | Cambia al directorio indicado. |
| `cd ..` | Sube un nivel en la estructura de directorios. |
| `cd ~` | Vuelve al directorio personal. |
| `cat archivo.txt` | Muestra el contenido de un archivo. |
| `less archivo.txt` | Permite recorrer el contenido; se sale con `q`. |
| `man ls` | Abre el manual del comando `ls`. |
| `mkdir practica` | Crea el directorio `practica`. |
| `touch notas.txt` | Crea un archivo vacío si no existe, o actualiza su fecha. |
| `cp origen destino` | Copia un archivo; se debe verificar el destino para evitar sobrescribir información. |
| `mv origen destino` | Mueve o renombra un archivo. |
| `id` | Muestra el identificador del usuario y los grupos a los que pertenece. |

El comando `sudo` permite ejecutar una acción con privilegios elevados cuando la cuenta está autorizada. Debe utilizarse únicamente cuando sea necesario y después de revisar el comando y sus rutas. El comando `rm` elimina archivos y su uso puede ser irreversible.

## 3. El comando `ls` y sus variantes

`ls` muestra el contenido de un directorio. Sus opciones pueden combinarse:

| Comando | Resultado |
| --- | --- |
| `ls` | Lista los nombres visibles del directorio actual. |
| `ls -l` | Muestra formato largo: permisos, propietario, grupo, tamaño, fecha y nombre, entre otros datos. |
| `ls -a` | Incluye los nombres ocultos que comienzan por punto, además de `.` y `..`. |
| `ls -la` | Combina formato largo y archivos ocultos. |
| `ls -lh` | Muestra tamaños en formato legible, por ejemplo K, M o G. |
| `ls -lt` | Ordena por fecha de modificación, con los más recientes primero. |
| `ls -l /var/log` | Lista otra ubicación sin cambiar el directorio actual. |
| `ls -ld /var/lib` | Muestra la información del propio directorio, no su contenido. |

Por ejemplo, en `drwx------`, la primera letra `d` indica un directorio. Los siguientes caracteres indican que el propietario puede leer, escribir y acceder al directorio, mientras que el grupo y los demás usuarios no tienen permisos. El modo `700` representa esos permisos para el propietario.

## 4. Elementos de una configuración de red

### Dirección IP

Una dirección IP identifica una interfaz dentro de una red. Un equipo puede tener varias direcciones si dispone, por ejemplo, de una interfaz física, una VPN o redes virtuales. Que una dirección exista no significa que sea accesible desde Internet o desde cualquier otra red.

### Máscara de red

La máscara indica qué parte de una dirección IPv4 identifica la red. La máscara `255.255.255.0` equivale a `/24`: los primeros 24 bits representan el prefijo de red. La máscara permite determinar si un destino pertenece a la misma subred o requiere una ruta hacia otra red.

### Puerta de enlace o gateway

La puerta de enlace predeterminada suele ser un router al que el equipo envía paquetes para destinos que no tienen una ruta más específica. La dirección concreta depende de la red; no siempre termina en `.1`.

### DNS

El sistema de nombres de dominio, o DNS, traduce nombres como `ejemplo.com` a direcciones IP. Si se puede acceder a un servicio mediante su IP pero no mediante su nombre, conviene revisar la resolución DNS, aunque también pueden existir otras causas.

## 5. Ejemplo de direccionamiento IPv4

Para la dirección de ejemplo `192.168.10.25/24`:

| Concepto | Valor |
| --- | --- |
| Dirección de host | `192.168.10.25` |
| Máscara | `255.255.255.0` |
| Red | `192.168.10.0/24` |
| Rango habitual de hosts | `192.168.10.1` a `192.168.10.254` |
| Broadcast | `192.168.10.255` |
| Hosts utilizables habituales | 254 |

Una puerta de enlace podría ser `192.168.10.1` si esa dirección corresponde al router configurado. Es un ejemplo didáctico; no debe copiarse a una red real sin conocer sus valores.

## 6. Consulta y diagnóstico de red

| Comando | Uso |
| --- | --- |
| `hostname -I` | Muestra las direcciones del equipo; puede haber varias. |
| `ip -br address` | Presenta un resumen de las interfaces y sus direcciones. |
| `ip address show` | Muestra información detallada de las interfaces. |
| `ip route` | Lista las rutas IPv4 y, si existe, la ruta predeterminada. |
| `resolvectl status` | Muestra información de DNS en equipos que usan systemd-resolved. |
| `ping -c 4 192.168.10.1` | Envía cuatro solicitudes a una dirección conocida de ejemplo. |
| `systemctl status nginx` | Consulta el estado del servicio Nginx. |
| `journalctl -u nginx -n 20 --no-pager` | Muestra los últimos mensajes registrados del servicio. |

La falta de respuesta a `ping` no demuestra por sí sola que un equipo esté apagado: las solicitudes ICMP pueden estar filtradas.

Durante la revisión de esta práctica, la interfaz local del servidor mostró `192.168.20.100/24` y la ruta predeterminada utilizaba `192.168.20.1`. La dirección `100.122.34.20` correspondía a la interfaz de Tailscale. Estos valores son una observación del momento y deben comprobarse de nuevo antes de usarlos.

## 7. Segmentación y configuración de red

La segmentación divide una red en partes para organizar dispositivos y controlar sus comunicaciones. Por ejemplo, `192.168.10.0/24` y `192.168.20.0/24` son subredes diferentes; la comunicación entre ellas requiere rutas y un dispositivo que haga el enrutamiento, además de las reglas pertinentes.

Una VLAN separa dominios de red en equipos compatibles. Para usarla correctamente se necesita coordinación entre los dispositivos de red y el equipo o máquina virtual. Las reglas de firewall permiten limitar qué tráfico puede circular entre redes.

En Ubuntu Server, la configuración persistente puede depender de Netplan u otro gestor. Antes de cambiar direcciones, rutas o DNS hay que identificar la interfaz y la herramienta en uso. Una modificación remota incorrecta puede cortar SSH; conviene contar con acceso a la consola de la máquina virtual y un método de reversión. En sistemas que usan Netplan, `sudo netplan try` permite probar una configuración con reversión si no se confirma a tiempo.

## 8. Actividades interactivas de la guía

La guía HTML incorpora tres minijuegos:

1. **Quiz de Linux y redes:** diez preguntas sobre comandos y conceptos de red, con puntuación y explicación de las respuestas.
2. **Laboratorio de subredes:** cuatro casos en los que se calculan dirección de red, broadcast y número de hosts utilizables.
3. **Detective de redes:** seis escenarios para practicar el diagnóstico de conexiones y servicios.

Los ejercicios funcionan como simulaciones en el navegador y no ejecutan comandos ni alteran la configuración del servidor. Se comprobó que los tres juegos cargan y ofrecen retroalimentación al responder un caso.

## 9. Conclusión

Conocer los comandos básicos de Linux facilita la exploración de archivos y la revisión de servicios. Comprender la IP, la máscara, la puerta de enlace y el DNS permite interpretar cómo se conecta un equipo y orientar el diagnóstico. Antes de modificar una red o ejecutar comandos con privilegios, es importante revisar la configuración real y disponer de una forma de recuperar el acceso.

**Guía interactiva:** [Linux y redes](http://100.122.34.20/static/linux-redes.html).
