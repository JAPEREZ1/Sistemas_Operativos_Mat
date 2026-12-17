from pathlib import Path
import re,subprocess
B=Path(__file__).resolve().parent
html=(B/'plantilla.html').read_text(encoding='utf-8')
for marker,filename in [('ESTILOS','estilos.css'),('CONTENIDO','contenido.js'),('INTERACCIONES','interacciones.js')]:
    source=(B/'fuente'/filename).read_text(encoding='utf-8')
    if filename.endswith('.js'):
        result=subprocess.run(['node','--check',str(B/'fuente'/filename)],capture_output=True,text=True)
        assert result.returncode==0,result.stderr
    html=html.replace('/* '+marker+' */',source)
assert not re.search(r'/\* (ESTILOS|CONTENIDO|INTERACCIONES) \*/',html)
assert '\ufffd' not in html
(B/'index.html').write_text(html,encoding='utf-8',newline='\n')
print('HTML autónomo generado y JavaScript validado: '+str(B/'index.html'))
