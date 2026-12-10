"""Pruebas de autorización, integridad y persistencia con una base temporal."""
import os
from pathlib import Path
import re
import secrets
import sqlite3
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
TEMP = tempfile.TemporaryDirectory()
PASSWORD = secrets.token_urlsafe(24)
os.environ.update(DATA_DIR=TEMP.name, ADMIN_USER='Pablo Mateo Ortega Loja',
                  ADMIN_PASSWORD=PASSWORD, SECRET_KEY=secrets.token_hex(32))
sys.path.insert(0, str(ROOT/'biblioteca'))
import app as library


class BibliotecaTests(unittest.TestCase):
    def setUp(self):
        library.app.config['TESTING'] = True
        self.client = library.app.test_client()
        with library.connect_db() as connection:
            connection.execute('DELETE FROM libros')
            connection.execute('DELETE FROM categorias')
            connection.execute("INSERT INTO categorias(id,nombre) VALUES (1,'Ciencia')")

    def token(self, path='/login'):
        response = self.client.get(path)
        match = re.search(r'name="_csrf" value="([^"]+)"', response.get_data(as_text=True))
        self.assertIsNotNone(match)
        return match.group(1)

    def login(self):
        response = self.client.post('/login', data={'_csrf': self.token(), 'username': library.ADMIN_USER, 'password': PASSWORD})
        self.assertEqual(response.status_code, 303)

    def book(self, **changes):
        data = {'codigo':'TEST-001','titulo':'Ciencia en la biblioteca','autor':'Pablo Ortega',
                'categoria_id':'1','anio':'2026','estado':'disponible','notas':'Prueba de persistencia'}
        data.update(changes)
        data['_csrf'] = self.token('/libros/nuevo')
        return self.client.post('/libros/nuevo', data=data)

    def count(self):
        with library.connect_db() as connection:
            return connection.execute('SELECT COUNT(*) FROM libros').fetchone()[0]

    def test_health_publica_exacta(self):
        response = self.client.get('/api/health')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {'ok':True})

    def test_sin_sesion_no_se_crean_editan_ni_eliminan_datos(self):
        for path in ('/libros/nuevo','/libros/1/editar','/libros/1/eliminar','/categorias','/categorias/1/eliminar'):
            response = self.client.post(path, data={'titulo':'Intento no autorizado'})
            self.assertEqual(response.status_code, 303)
            self.assertIn('/login', response.location)
        self.assertEqual(self.count(), 0)

    def test_credenciales_incorrectas_y_cierre_de_sesion(self):
        response = self.client.post('/login', data={'_csrf':self.token(), 'username':library.ADMIN_USER, 'password':secrets.token_urlsafe(25)})
        self.assertEqual(response.status_code, 401)
        self.login()
        response = self.client.post('/logout', data={'_csrf':self.token('/')})
        self.assertEqual(response.status_code, 303)
        self.assertEqual(self.client.get('/libros/nuevo').status_code, 303)

    def test_crud_completo_y_datos_en_una_nueva_conexion(self):
        self.login()
        self.assertEqual(self.book().status_code, 303)
        self.assertIn('Ciencia en la biblioteca', self.client.get('/').get_data(as_text=True))
        with library.connect_db() as connection:
            record = connection.execute("SELECT * FROM libros WHERE codigo='TEST-001'").fetchone()
        book_id = record['id']
        edited = {'_csrf':self.token(f'/libros/{book_id}/editar'), 'codigo':'TEST-001', 'titulo':'Título actualizado',
                  'autor':'Pablo Ortega','categoria_id':'1','anio':'2025','estado':'prestado','notas':'Cambio persistente'}
        self.assertEqual(self.client.post(f'/libros/{book_id}/editar',data=edited).status_code,303)
        with sqlite3.connect(library.DB_PATH) as fresh:
            self.assertEqual(fresh.execute('SELECT titulo,estado FROM libros WHERE id=?',(book_id,)).fetchone(), ('Título actualizado','prestado'))
        self.assertTrue(library.DB_PATH.is_file())
        self.assertEqual(self.client.post(f'/libros/{book_id}/eliminar',data={'_csrf':self.token('/')}).status_code,303)
        self.assertEqual(self.count(),0)

    def test_validaciones_evitan_registros_incompletos(self):
        self.login()
        self.assertEqual(self.book(titulo='x').status_code,400)
        self.assertEqual(self.book(categoria_id='99999').status_code,400)
        self.assertEqual(self.book(anio='no-es-un-año').status_code,400)
        self.assertEqual(self.book(estado='inexistente').status_code,400)
        self.assertEqual(self.count(),0)

    def test_codigo_duplicado_no_sobrescribe_el_libro(self):
        self.login()
        self.assertEqual(self.book().status_code,303)
        self.assertEqual(self.book(titulo='Otro libro').status_code,400)
        self.assertEqual(self.count(),1)

    def test_relacion_impide_eliminar_una_categoria_en_uso(self):
        self.login()
        self.book()
        response = self.client.post('/categorias/1/eliminar',data={'_csrf':self.token('/categorias')},follow_redirects=True)
        self.assertIn('libros asociados',response.get_data(as_text=True))
        with library.connect_db() as connection:
            self.assertIsNotNone(connection.execute('SELECT id FROM categorias WHERE id=1').fetchone())
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute("INSERT INTO libros(codigo,titulo,autor,categoria_id) VALUES ('FK','Prueba','Autor',999)")

    def test_categoria_nueva_y_eliminacion_sin_libros(self):
        self.login()
        self.client.post('/categorias',data={'_csrf':self.token('/categorias'),'nombre':'Ensayo','descripcion':'Prueba'})
        with library.connect_db() as connection:
            category_id=connection.execute("SELECT id FROM categorias WHERE nombre='Ensayo'").fetchone()['id']
        self.assertEqual(self.client.post(f'/categorias/{category_id}/eliminar',data={'_csrf':self.token('/categorias')}).status_code,303)
        with library.connect_db() as connection:
            self.assertIsNone(connection.execute('SELECT id FROM categorias WHERE id=?',(category_id,)).fetchone())

    def test_csrf_impide_publicaciones_sin_token(self):
        self.login()
        response=self.client.post('/libros/nuevo',data={'titulo':'Petición sin token'})
        self.assertEqual(response.status_code,400)
        self.assertEqual(self.count(),0)

    def test_busqueda_parametrizada_y_html_escapado(self):
        self.login()
        self.book(titulo='<script>alert(1)</script>')
        html=self.client.get('/').get_data(as_text=True)
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;',html)
        self.assertNotIn('<script>alert(1)</script>',html)
        filtered=self.client.get('/',query_string={'q':"' OR 1=1 --"}).get_data(as_text=True)
        self.assertIn('No encontramos coincidencias',filtered)
        self.assertEqual(self.count(),1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
