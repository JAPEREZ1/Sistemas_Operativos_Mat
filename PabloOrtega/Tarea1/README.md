# Estante · Biblioteca publicada en Ubuntu Server

**Pablo Mateo Ortega Loja · Sistemas Operativos · Instituto Sudamericano · 4.º semestre.**

Estante permite organizar una biblioteca mediante un catálogo con búsqueda y filtros. Los libros se relacionan con sus categorías en una base SQLite. El administrador puede crear, editar y eliminar registros desde una interfaz adaptada a computadoras y celulares. Se desarrolló con Flask y se desplegó en Ubuntu Server con Gunicorn, systemd y Nginx, con permisos limitados, firewall y respaldos programados.

- [Leer el informe completo y sus capturas](informe.md).
- [Descargar el código del proyecto en ZIP](biblioteca.zip).
- [Consultar el código y las instrucciones para ejecutarlo](biblioteca/README.md).
- [Ver los resultados de las pruebas](verificacion.json).
- [Ver las evidencias](evidencias/).

## Ver la aplicación

Dirección comprobada en la práctica: **<http://192.168.21.188/>**.

La VM `Ubuntu Server` debe estar encendida y el navegador debe tener acceso a la misma red. Una dirección DHCP puede cambiar al conectarse a otra Wi-Fi. Para conocer la dirección actual, ejecuta `hostname -I` en Ubuntu.

El catálogo es público. El botón **Iniciar sesión** permite administrar los libros con el usuario **Pablo Mateo Ortega Loja** y la contraseña entregada por separado. Las credenciales no están incluidas en este repositorio.

## Contenido entregado

```text
informe.md             Informe de la práctica y resolución de los cuatro retos
biblioteca.zip         Código sin contraseñas ni base de datos privada
biblioteca/            Flask, plantillas, estilos y archivos de despliegue
tests/                 Diez pruebas automatizadas
evidencias/            Capturas reales de la ejecución
verificacion.json      Resultados de navegador, recuperación y reinicio
```

Se comprobó un reinicio real de Ubuntu: los servicios arrancaron automáticamente y el registro `PERSIST-20261210` conservó todos los campos comparados en SQLite.

Para detener la VM al terminar una presentación, utiliza `sudo poweroff` dentro de Ubuntu. Al volver a encenderla, `biblioteca` y `nginx` están habilitados para iniciar automáticamente.
