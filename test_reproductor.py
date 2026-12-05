"""
Pruebas automáticas del reproductor.

Crean canciones .wav de prueba en una carpeta temporal y usan el controlador de
audio "dummy", así que no necesitan bocinas ni archivos reales.

Ejecutar:  python -m unittest -v test_reproductor
"""
import os
import struct
import tempfile
import time
import unittest
import wave

os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import tkinter as tk
from unittest import mock

import reproductor
from reproductor import ReproductorMusica, formato_tiempo


def crear_wav(ruta, segundos):
    """Escribe un archivo .wav de silencio con la duración indicada."""
    with wave.open(ruta, "wb") as archivo:
        archivo.setnchannels(1)
        archivo.setsampwidth(2)
        archivo.setframerate(8000)
        archivo.writeframes(struct.pack("<h", 0) * 8000 * segundos)


class PruebasReproductor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.carpeta = tempfile.mkdtemp()
        for nombre, segundos in (("b_segunda.wav", 3), ("a_primera.wav", 2), ("c_tercera.wav", 1)):
            crear_wav(os.path.join(cls.carpeta, nombre), segundos)
        open(os.path.join(cls.carpeta, "notas.txt"), "w").close()   # no es audio: se ignora
        cls.parches = [mock.patch.object(reproductor.messagebox, m)
                       for m in ("showinfo", "showwarning", "showerror")]
        for parche in cls.parches:
            parche.start()
        cls.raiz = tk.Tk()
        cls.raiz.withdraw()
        cls.app = ReproductorMusica(cls.raiz, carpeta=cls.carpeta)

    @classmethod
    def tearDownClass(cls):
        cls.app.cerrar()
        for parche in cls.parches:
            parche.stop()

    def esperar(self, segundos):
        fin = time.time() + segundos
        while time.time() < fin:
            self.raiz.update()
            time.sleep(0.02)

    def setUp(self):
        self.app.detener()
        self.app.lista.selection_set("0")

    def test_formato_tiempo(self):
        self.assertEqual(formato_tiempo(0), "00:00")
        self.assertEqual(formato_tiempo(125), "02:05")
        self.assertEqual(formato_tiempo(-3), "00:00")

    def test_carga_solo_audio_y_en_orden(self):
        titulos = [c["titulo"] for c in self.app.canciones]
        self.assertEqual(titulos, ["a_primera", "b_segunda", "c_tercera"])
        self.assertAlmostEqual(self.app.canciones[1]["duracion"], 3, delta=0.1)

    def test_reproducir_pausar_reanudar_detener(self):
        self.app.reproducir()
        self.assertEqual(self.app.estado, "reproduciendo")
        self.app.pausar()
        self.assertEqual(self.app.estado, "pausado")
        self.app.reproducir()
        self.assertEqual(self.app.estado, "reproduciendo")
        self.app.detener()
        self.assertEqual(self.app.estado, "detenido")
        self.assertEqual(self.app.lbl_transcurrido.cget("text"), "00:00")

    def test_titulo_de_la_cancion_actual(self):
        self.app.lista.selection_set("1")
        self.app.reproducir()
        self.assertEqual(self.app.lbl_titulo.cget("text"), "b_segunda")

    def test_adelantar_y_retroceder_dan_la_vuelta(self):
        self.app._reproducir_indice(2)
        self.app.adelantar()
        self.assertEqual(self.app.indice, 0)
        self.app.retroceder()
        self.assertEqual(self.app.indice, 2)

    def test_volumen(self):
        self.app.cambiar_volumen(25)
        self.assertAlmostEqual(reproductor.mixer.music.get_volume(), 0.25, delta=0.01)
        self.assertEqual(self.app.lbl_volumen.cget("text"), "25 %")

    def test_al_terminar_la_ultima_se_detiene(self):
        self.app._reproducir_indice(2)          # dura 1 segundo
        self.esperar(1.8)
        self.assertEqual(self.app.estado, "detenido")


if __name__ == "__main__":
    unittest.main(verbosity=2)
