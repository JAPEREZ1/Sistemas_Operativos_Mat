'use strict';
// Banco de preguntas sobre comandos de Linux, de nivel 1 (muy fácil) a 5 (el más difícil de la partida).
// Formato: [texto, correcta, falsa1, falsa2, explicación]
const rint = (a, b) => a + Math.floor(Math.random() * (b - a + 1));
const mezclar = (a) => { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const k = rint(0, i); [a[i], a[k]] = [a[k], a[i]]; } return a; };

const BANCO = {
  1: [
    ['¿Qué comando muestra los archivos de la carpeta actual?', 'ls', 'cd', 'pwd', 'ls (list) lista el contenido de un directorio.'],
    ['¿Qué comando muestra en qué carpeta estás?', 'pwd', 'ls', 'whoami', 'pwd = print working directory.'],
    ['¿Qué comando cambia de carpeta?', 'cd', 'mv', 'ls', 'cd = change directory.'],
    ['¿Qué comando crea una carpeta nueva?', 'mkdir', 'touch', 'rmdir -n', 'mkdir = make directory.'],
    ['¿Qué comando muestra el nombre del usuario actual?', 'whoami', 'pwd', 'who -x', 'whoami = "¿quién soy?".'],
    ['¿Qué comando limpia la pantalla de la terminal?', 'clear', 'ls', 'erase', 'clear borra lo que se ve en la terminal.'],
    ['¿Qué comando muestra el contenido de un archivo de texto?', 'cat archivo.txt', 'ls archivo.txt', 'cd archivo.txt', 'cat imprime el contenido de un archivo.'],
    ['¿Qué comando crea un archivo vacío llamado nota.txt?', 'touch nota.txt', 'mkdir nota.txt', 'cd nota.txt', 'touch crea un archivo vacío (o actualiza su fecha).'],
    ['¿Qué comando copia a.txt como b.txt?', 'cp a.txt b.txt', 'mv a.txt', 'ls a.txt b.txt', 'cp = copy.'],
    ['¿Qué comando muestra la fecha y hora del sistema?', 'date', 'time -d', 'clock', 'date imprime fecha y hora.'],
    ['¿Qué comando muestra el manual de otro comando, por ejemplo ls?', 'man ls', 'help.ls', 'ls --man-all', 'man abre el manual de un comando.'],
    ['¿Qué significa el símbolo ~ en una ruta?', 'Tu carpeta personal (home)', 'La carpeta raíz', 'La carpeta anterior', '~ es tu carpeta de usuario, por ejemplo /home/alumno.'],
  ],
  2: [
    ['¿Qué comando borra el archivo viejo.txt?', 'rm viejo.txt', 'rmdir viejo.txt', 'del viejo.txt', 'rm = remove. rmdir solo borra carpetas vacías.'],
    ['¿Qué comando mueve o renombra un archivo?', 'mv', 'cp', 'rn', 'mv sirve para mover y también para renombrar.'],
    ['¿Qué comando muestra los archivos ocultos también?', 'ls -a', 'ls -l', 'ls -h', '-a (all) incluye los que empiezan con punto.'],
    ['¿Qué opción de ls muestra permisos, dueño y tamaño?', 'ls -l', 'ls -a', 'ls -r', '-l = formato largo.'],
    ['¿Qué comando escribe "hola" en la terminal?', 'echo hola', 'print hola', 'say hola', 'echo imprime un texto.'],
    ['¿Qué comando muestra las primeras 10 líneas de un archivo?', 'head archivo', 'tail archivo', 'top archivo', 'head = cabeza (inicio); tail = cola (final).'],
    ['¿Qué comando cuenta las líneas de un archivo?', 'wc -l archivo', 'ls -l archivo', 'count archivo', 'wc -l cuenta líneas.'],
    ['¿Qué comando busca la palabra "error" dentro de log.txt?', 'grep error log.txt', 'find error log.txt', 'cat error > log.txt', 'grep busca texto dentro de archivos.'],
    ['¿Qué comando borra una carpeta con todo su contenido?', 'rm -r carpeta', 'rmdir carpeta', 'rm carpeta', '-r (recursivo) permite borrar carpetas llenas. ¡Cuidado!'],
    ['¿Qué comando copia una carpeta completa?', 'cp -r origen destino', 'cp origen destino', 'mv -c origen destino', 'Para copiar carpetas hace falta -r (recursivo).'],
    ['¿Qué comando te lleva a la carpeta anterior (un nivel arriba)?', 'cd ..', 'cd .', 'cd ~~', '.. es la carpeta padre; . es la actual.'],
    ['¿Qué comando muestra el historial de comandos que escribiste?', 'history', 'log -c', 'last -h', 'history lista tus comandos anteriores.'],
  ],
  3: [
    ['¿Qué comando da permiso de ejecución a script.sh?', 'chmod +x script.sh', 'chown +x script.sh', 'exec script.sh', 'chmod cambia permisos; +x agrega ejecución.'],
    ['¿Qué comando muestra los procesos que se están ejecutando?', 'ps aux', 'ls -p', 'proc list', 'ps muestra procesos; aux = todos, con detalle.'],
    ['¿Qué comando termina el proceso con PID 1234?', 'kill 1234', 'stop 1234', 'ps -k 1234', 'kill envía una señal (por defecto SIGTERM).'],
    ['¿Qué comando muestra el uso de CPU y memoria en tiempo real?', 'top', 'df', 'free -t', 'top se actualiza constantemente.'],
    ['¿Qué comando muestra el espacio libre en los discos?', 'df -h', 'du -h', 'ls -d', 'df = disk free. du mide el tamaño de carpetas.'],
    ['¿Qué comando ejecuta otro comando como administrador?', 'sudo', 'su -x', 'admin', 'sudo = superuser do.'],
    ['¿Qué hace el comando: ls > lista.txt?', 'Guarda la salida de ls en lista.txt', 'Compara ls con lista.txt', 'Borra lista.txt', '> redirige la salida a un archivo (lo sobrescribe).'],
    ['¿Qué hace el comando: cat a.txt | grep hola?', 'Muestra solo las líneas de a.txt con "hola"', 'Borra "hola" de a.txt', 'Copia a.txt a hola', 'La barra | pasa la salida de un comando al siguiente.'],
    ['¿Qué comando muestra cuánta memoria RAM hay libre?', 'free -h', 'df -h', 'ram -h', 'free muestra memoria usada y libre.'],
    ['¿Qué comando cambia el dueño de archivo.txt a ana?', 'sudo chown ana archivo.txt', 'chmod ana archivo.txt', 'owner ana archivo.txt', 'chown = change owner.'],
    ['¿Qué significa chmod 755 en el permiso rwxr-xr-x?', 'Dueño todo; grupo y otros leer y ejecutar', 'Todos pueden escribir', 'Solo el dueño puede leer', '7 = rwx, 5 = r-x.'],
    ['¿Qué hace >> en: echo hola >> a.txt?', 'Agrega "hola" al final de a.txt', 'Reemplaza todo a.txt', 'Lee a.txt', '>> añade al final; > sobrescribe.'],
  ],
  4: [
    ['¿Qué comando busca archivos llamados notas.txt desde la carpeta actual?', 'find . -name notas.txt', 'grep notas.txt .', 'ls -find notas.txt', 'find recorre carpetas buscando por nombre.'],
    ['¿Qué comando busca "root" en todos los archivos de /etc?', 'grep -r root /etc', 'find root /etc', 'cat -r root /etc', 'grep -r busca texto recursivamente.'],
    ['¿Qué comando crea un enlace simbólico llamado acceso hacia /var/log?', 'ln -s /var/log acceso', 'ln /var/log acceso -s0', 'link -s acceso /var/log', 'ln -s destino nombre_del_enlace.'],
    ['¿Qué comando instala nginx en Ubuntu?', 'sudo apt install nginx', 'sudo get nginx', 'apt remove nginx', 'apt es el gestor de paquetes de Ubuntu.'],
    ['¿Qué comando muestra el estado del servicio nginx?', 'systemctl status nginx', 'service nginx --ps', 'ps nginx status', 'systemctl controla los servicios de systemd.'],
    ['¿Qué comando crea un archivo comprimido backup.tar.gz de la carpeta datos?', 'tar -czf backup.tar.gz datos', 'zip backup.tar.gz datos', 'tar -x backup.tar.gz', 'tar -czf = crear (c), comprimir gzip (z), archivo (f).'],
    ['¿Qué comando muestra solo las últimas líneas de un log y sigue actualizándose?', 'tail -f log.txt', 'head -f log.txt', 'cat -f log.txt', 'tail -f sigue el archivo en vivo.'],
    ['¿Qué permisos en octal equivalen a rw-r--r--?', '644', '755', '600', 'rw- = 6, r-- = 4, r-- = 4.'],
    ['¿Qué comando permite conectarte a otro servidor de forma segura?', 'ssh usuario@servidor', 'telnet -s servidor', 'connect usuario servidor', 'ssh = Secure Shell.'],
    ['¿Qué comando muestra tu dirección IP?', 'ip a', 'ip -x', 'ifup', '"ip a" (ip address) muestra las interfaces y sus IP.'],
    ['¿Qué comando muestra el tamaño de cada carpeta en formato legible?', 'du -sh *', 'df -sh *', 'ls -size', 'du = disk usage; -h legible, -s resumen.'],
    ['¿Qué comando reinicia el servicio nginx?', 'sudo systemctl restart nginx', 'sudo restart nginx.service -x', 'systemctl reboot nginx', 'systemctl restart reinicia un servicio.'],
  ],
  5: [
    ['¿Qué comando permite que nginx arranque solo al encender el servidor?', 'sudo systemctl enable nginx', 'sudo systemctl start nginx', 'sudo systemctl boot nginx', 'start lo inicia ahora; enable lo deja para el próximo arranque.'],
    ['¿Qué comando revisa si la configuración de nginx tiene errores?', 'sudo nginx -t', 'nginx --check-all -x', 'systemctl test nginx', 'nginx -t prueba la configuración antes de recargar.'],
    ['¿Qué comando muestra los logs de un servicio systemd, por ejemplo kernelpanic?', 'journalctl -u kernelpanic', 'cat /dev/kernelpanic', 'systemctl logs -p kernelpanic', 'journalctl lee el diario de systemd; -u filtra por servicio.'],
    ['¿Qué comando muestra los puertos TCP en escucha y qué proceso los usa?', 'sudo ss -tulpn', 'ls -port', 'netstat -d', 'ss -tulpn lista sockets en escucha con su proceso.'],
    ['¿Qué comando abre el puerto 80 en el firewall ufw?', 'sudo ufw allow 80', 'sudo ufw open 80/x', 'sudo iptables 80', 'ufw allow <puerto> permite el tráfico.'],
    ['¿Qué comando edita las tareas programadas (cron) de tu usuario?', 'crontab -e', 'cron -edit', 'at -c', 'crontab -e abre tu tabla de tareas programadas.'],
    ['¿Qué hace: chmod 600 /etc/mijuego.env?', 'Solo el dueño puede leer y escribir el archivo', 'Todos pueden leerlo', 'Nadie puede leerlo', '6 = rw- para el dueño; 0 para grupo y otros. Ideal para claves.'],
    ['¿Qué comando muestra los 5 procesos con mayor uso de memoria?', 'ps aux --sort=-%mem | head -5', 'top -m 5 --kill', 'ps -mem 5', 'Ordenar con --sort y recortar con head.'],
    ['¿Qué comando cambia el permiso de todos los .sh de la carpeta a ejecutables?', 'chmod +x *.sh', 'chmod *.sh +x -r0', 'exec *.sh', '*.sh es un comodín que la terminal expande a todos los archivos .sh.'],
    ['¿Qué comando muestra cuántas veces aparece "error" en log.txt?', 'grep -c error log.txt', 'wc -error log.txt', 'cat error | log.txt', 'grep -c cuenta las líneas que coinciden.'],
    ['¿Qué comando recarga la configuración de systemd tras editar un archivo .service?', 'sudo systemctl daemon-reload', 'sudo systemctl reload-all -d', 'sudo reboot -s', 'daemon-reload vuelve a leer los archivos de unidades.'],
    ['¿Qué comando permite ver quién tiene abierto el puerto 8000?', 'sudo lsof -i :8000', 'ls -i 8000', 'who -p 8000', 'lsof lista archivos y sockets abiertos; -i filtra por red.'],
  ],
};

const TEMA = { 1: 'Comandos básicos', 2: 'Archivos y texto', 3: 'Permisos y procesos', 4: 'Búsqueda y servicios', 5: 'Administración' };

// Devuelve una pregunta del nivel pedido (1 a 5), evitando repetir la anterior.
function generarPregunta(nivel, evitar) {
  const lista = BANCO[Math.min(5, Math.max(1, nivel))];
  const disponibles = lista.filter((p) => p[0] !== evitar);
  const [texto, ok, f1, f2, explicacion] = disponibles[rint(0, disponibles.length - 1)];
  const opciones = mezclar([ok, f1, f2]);
  return { tema: TEMA[nivel] || 'Linux', texto, opciones, correcta: opciones.indexOf(ok), explicacion };
}
module.exports = { generarPregunta };
