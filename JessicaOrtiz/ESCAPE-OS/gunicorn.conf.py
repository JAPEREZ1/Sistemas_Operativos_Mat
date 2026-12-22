"""Configuración de Gunicorn para ESCAPE OS (Ubuntu Server).

Se usa desde la unidad systemd:
    /opt/escape-os/venv/bin/gunicorn --config /opt/escape-os/gunicorn.conf.py wsgi:app

Escucha únicamente en 127.0.0.1:8000; Nginx publica el puerto 80.
Con 2 procesos y 4 hilos por proceso (8 peticiones concurrentes) se atiende
cómodamente a 10 jugadores simultáneos sobre SQLite en modo WAL.
"""
bind = "127.0.0.1:8000"
workers = 2
worker_class = "gthread"
threads = 4
timeout = 60
graceful_timeout = 30
keepalive = 5
accesslog = "-"
errorlog = "-"
capture_output = True
