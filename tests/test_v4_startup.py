"""Regresiones: misma carpeta, puertos exclusivos y cache de versiones antiguas."""
import os
from pathlib import Path
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
import iniciar_laboratorio as launcher
from server import LocalHTTPServer, Handler

class StartupV4Tests(unittest.TestCase):
    def test_windows_exclusive_even_when_old_server_reuses_port(self):
        old = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        try:
            with self.assertRaises(OSError):
                duplicate = LocalHTTPServer(('127.0.0.1', old.server_port), Handler)
                duplicate.server_close()
        finally:
            old.server_close()

    def test_two_executions_get_different_ports(self):
        first = LocalHTTPServer(('127.0.0.1', 0), Handler)
        second = LocalHTTPServer(('127.0.0.1', 0), Handler)
        try:
            self.assertNotEqual(first.server_port, second.server_port)
        finally:
            first.server_close(); second.server_close()

    def test_absolute_backend_and_uncached_identical_frontend(self):
        before = Path.cwd()
        try:
            with tempfile.TemporaryDirectory(prefix='v4 otra carpeta ') as tmp:
                Path(tmp, 'server.py').write_text("raise RuntimeError('Servidor incorrecto')")
                Path(tmp, 'index.html').write_text('Pagina incorrecta')
                os.chdir(tmp)
                lab = launcher.load_backend()
                self.assertEqual(lab.ROOT, launcher.ROOT)
                srv = lab.LocalHTTPServer(('127.0.0.1', 0), lab.Handler)
                worker = threading.Thread(target=srv.serve_forever, daemon=True)
                worker.start()
                try:
                    hashes, token = launcher.verify_http(lab, srv.server_port)
                    self.assertEqual(len(hashes), len(launcher.CRITICAL))
                    self.assertEqual(token, lab.TOKEN)
                    self.assertIn('assets/js/dengue_math.js', hashes)
                finally:
                    srv.shutdown(); srv.server_close(); worker.join(3)
                os.chdir(before)
        finally:
            os.chdir(before)

if __name__ == '__main__':
    unittest.main()
