"""
Reproductor de música en Python
Proyecto integrador, etapa 2: Algoritmos en Inteligencia Artificial

Bibliotecas:
    - tkinter y tkinter.filedialog: interfaz gráfica y cuadro de diálogo de carpetas
    - pygame.mixer (paquete pygame-ce): carga y reproducción del audio
    - os: lectura de la carpeta de canciones
    - mutagen (opcional): duración de cada canción sin decodificar el archivo

Formatos admitidos: .mp3, .ogg y .wav
Atajos: Espacio = reproducir/pausa, Flecha izquierda/derecha = -10 s / +10 s
"""

# ---------------------------------------------------------------------------
# b) Importación de bibliotecas
# ---------------------------------------------------------------------------
import os

os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"   # oculta el saludo de pygame en la terminal

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import pygame
from pygame import mixer

try:                                    # mutagen es opcional: si no está, se usa pygame
    from mutagen import File as leer_metadatos
except ImportError:
    leer_metadatos = None

# ---------------------------------------------------------------------------
# Configuración
# ---------------------------------------------------------------------------
FORMATOS = (".mp3", ".ogg", ".wav")
SALTO_SEGUNDOS = 10
VOLUMEN_INICIAL = 70
INTERVALO_MS = 250
CARPETA_INICIAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "musica")

# Paleta de colores (tema oscuro)
FONDO = "#121212"
TARJETA = "#1c1c1c"
BOTON = "#2a2a2a"
BOTON_ACTIVO = "#3a3a3a"
TEXTO = "#ffffff"
TEXTO_SECUNDARIO = "#b3b3b3"
TEXTO_TENUE = "#7a7a7a"
ACENTO = "#1db954"
ACENTO_ACTIVO = "#1ed760"
ACENTO_OSCURO = "#163d26"
PISTA = "#404040"
FUENTE = "Segoe UI"


def formato_tiempo(segundos):
    """Convierte segundos a texto mm:ss (por ejemplo, 125 -> '02:05')."""
    segundos = max(0, int(segundos))
    return f"{segundos // 60:02d}:{segundos % 60:02d}"


def duracion_archivo(ruta):
    """Duración en segundos. Usa mutagen (rápido) y, si no puede, pygame."""
    if leer_metadatos is not None:
        try:
            info = leer_metadatos(ruta)
            if info is not None and info.info.length:
                return float(info.info.length)
        except Exception:
            pass
    try:
        return mixer.Sound(ruta).get_length()
    except pygame.error:
        return 0.0


# ---------------------------------------------------------------------------
# Componentes visuales dibujados con Canvas
# ---------------------------------------------------------------------------
class BotonIcono(tk.Canvas):
    """Botón circular con un icono dibujado (no depende de fuentes ni imágenes)."""

    def __init__(self, padre, icono, comando, tamano=48, principal=False):
        super().__init__(padre, width=tamano, height=tamano, bg=FONDO,
                         highlightthickness=0, cursor="hand2")
        self.icono, self.comando, self.t = icono, comando, tamano
        self.color = ACENTO if principal else BOTON
        self.color_activo = ACENTO_ACTIVO if principal else BOTON_ACTIVO
        self.color_icono = FONDO if principal else TEXTO
        self._dibujar(self.color)
        self.bind("<Enter>", lambda e: self._dibujar(self.color_activo))
        self.bind("<Leave>", lambda e: self._dibujar(self.color))
        self.bind("<Button-1>", lambda e: self.comando())

    def _dibujar(self, relleno):
        self.delete("all")
        t, c = self.t, self.t / 2
        self.create_oval(1, 1, t - 1, t - 1, fill=relleno, outline="")
        k, color = t / 48, self.color_icono
        tri = lambda x, d: (x, c - 8 * k, x, c + 8 * k, x + d * 12 * k, c)
        if self.icono == "reproducir":
            self.create_polygon(c - 5 * k, c - 9 * k, c - 5 * k, c + 9 * k, c + 9 * k, c, fill=color)
        elif self.icono == "pausa":
            self.create_rectangle(c - 7 * k, c - 8 * k, c - 2 * k, c + 8 * k, fill=color, outline="")
            self.create_rectangle(c + 2 * k, c - 8 * k, c + 7 * k, c + 8 * k, fill=color, outline="")
        elif self.icono == "detener":
            self.create_rectangle(c - 7 * k, c - 7 * k, c + 7 * k, c + 7 * k, fill=color, outline="")
        elif self.icono == "anterior":
            self.create_rectangle(c - 9 * k, c - 8 * k, c - 6 * k, c + 8 * k, fill=color, outline="")
            self.create_polygon(*tri(c + 7 * k, -1), fill=color)
        elif self.icono == "siguiente":
            self.create_polygon(*tri(c - 7 * k, 1), fill=color)
            self.create_rectangle(c + 6 * k, c - 8 * k, c + 9 * k, c + 8 * k, fill=color, outline="")
        elif self.icono == "devolver":
            self.create_polygon(*tri(c, -1), fill=color)
            self.create_polygon(*tri(c + 11 * k, -1), fill=color)
        elif self.icono == "avanzar":
            self.create_polygon(*tri(c - 11 * k, 1), fill=color)
            self.create_polygon(*tri(c, 1), fill=color)


class BarraDeslizable(tk.Canvas):
    """Barra dibujada que se mueve con clic o arrastre.

    Se usa para el progreso de la canción (avisa al soltar) y para el volumen
    (continuo=True: avisa mientras se arrastra).
    """

    def __init__(self, padre, al_soltar, alto=18, ancho=None, continuo=False):
        super().__init__(padre, height=alto, bg=FONDO, highlightthickness=0, cursor="hand2")
        if ancho:
            self.configure(width=ancho)
        self.al_soltar, self.continuo = al_soltar, continuo
        self.fraccion, self.arrastrando = 0.0, False
        self.bind("<Configure>", lambda e: self._dibujar())
        self.bind("<Button-1>", self._mover)
        self.bind("<B1-Motion>", self._mover)
        self.bind("<ButtonRelease-1>", self._soltar)

    def fijar(self, fraccion):
        if not self.arrastrando:
            self.fraccion = min(max(fraccion, 0.0), 1.0)
            self._dibujar()

    def _x(self, fraccion):
        return 8 + fraccion * (self.winfo_width() - 16)

    def _dibujar(self):
        self.delete("all")
        y, x = self.winfo_height() / 2, self._x(self.fraccion)
        self.create_line(8, y, self.winfo_width() - 8, y, fill=PISTA, width=5, capstyle="round")
        self.create_line(8, y, x, y, fill=ACENTO, width=5, capstyle="round")
        self.create_oval(x - 7, y - 7, x + 7, y + 7, fill=TEXTO, outline="")

    def _mover(self, evento):
        self.arrastrando = True
        ancho = max(self.winfo_width() - 16, 1)
        self.fraccion = min(max((evento.x - 8) / ancho, 0.0), 1.0)
        self._dibujar()
        if self.continuo:
            self.al_soltar(self.fraccion)

    def _soltar(self, _evento):
        self.arrastrando = False
        self.al_soltar(self.fraccion)


# ---------------------------------------------------------------------------
# Aplicación
# ---------------------------------------------------------------------------
class ReproductorMusica:
    """Ventana principal: interfaz, lista de reproducción y control del audio."""

    def __init__(self, raiz, carpeta=CARPETA_INICIAL):
        self.raiz = raiz
        mixer.init()

        # Estado: "detenido", "reproduciendo" o "pausado"
        self.estado = "detenido"
        self.carpeta = ""
        self.canciones = []        # lista de dicts: nombre, titulo, ruta, duracion
        self.indice = -1           # canción actual
        self.inicio = 0.0          # segundo desde el que arrancó la reproducción (por los saltos)

        self._configurar_estilos()
        self._crear_interfaz()
        self.cambiar_volumen(VOLUMEN_INICIAL)

        if carpeta and os.path.isdir(carpeta):          # e) carpeta específica al iniciar
            self.cargar_canciones(carpeta)

        self.raiz.bind_all("<space>", lambda e: self.alternar())
        self.raiz.bind_all("<Left>", lambda e: self.devolver())
        self.raiz.bind_all("<Right>", lambda e: self.avanzar())
        self.raiz.protocol("WM_DELETE_WINDOW", self.cerrar)
        self._actualizar_tiempo()

    # -----------------------------------------------------------------------
    # f) Interfaz gráfica
    # -----------------------------------------------------------------------
    def _configurar_estilos(self):
        self.raiz.title("Reproductor de música")
        self.raiz.geometry("760x720")
        self.raiz.minsize(680, 640)
        self.raiz.configure(bg=FONDO)
        estilo = ttk.Style(self.raiz)
        estilo.theme_use("clam")
        estilo.configure("Lista.Treeview", background=TARJETA, fieldbackground=TARJETA,
                         foreground=TEXTO, rowheight=30, borderwidth=0, font=(FUENTE, 11))
        estilo.map("Lista.Treeview", background=[("selected", ACENTO_OSCURO)],
                   foreground=[("selected", TEXTO)])
        estilo.configure("Lista.Treeview.Heading", background=FONDO, foreground=TEXTO_TENUE,
                         borderwidth=0, relief="flat", font=(FUENTE, 9, "bold"))
        estilo.map("Lista.Treeview.Heading", background=[("active", FONDO)])
        estilo.layout("Lista.Treeview", [("Lista.Treeview.treearea", {"sticky": "nswe"})])
        estilo.configure("Oscuro.Vertical.TScrollbar", background=BOTON, troughcolor=TARJETA,
                         bordercolor=TARJETA, arrowcolor=TEXTO_SECUNDARIO, relief="flat")

    def _etiqueta(self, padre, texto="", tamano=10, color=TEXTO, negrita=False, **opciones):
        fuente = (FUENTE, tamano, "bold") if negrita else (FUENTE, tamano)
        return tk.Label(padre, text=texto, bg=padre["bg"], fg=color, font=fuente, **opciones)

    def _crear_interfaz(self):
        # Encabezado: título, carpeta y botón para abrir otra carpeta
        encabezado = tk.Frame(self.raiz, bg=FONDO, padx=24, pady=18)
        encabezado.pack(fill="x")
        self._etiqueta(encabezado, "Reproductor de música", 18, negrita=True).pack(side="left")
        tk.Button(encabezado, text="Abrir carpeta...", command=self.abrir_carpeta,
                  bg=BOTON, fg=TEXTO, activebackground=BOTON_ACTIVO, activeforeground=TEXTO,
                  relief="flat", bd=0, highlightthickness=0, padx=16, pady=7, font=(FUENTE, 10),
                  cursor="hand2"
                  ).pack(side="right")
        self.lbl_carpeta = self._etiqueta(self.raiz, "Ninguna carpeta cargada", 9,
                                          TEXTO_TENUE, anchor="w", padx=24)
        self.lbl_carpeta.pack(fill="x")

        # d) Tarjeta "Ahora suena" con el título de la canción
        tarjeta = tk.Frame(self.raiz, bg=TARJETA, padx=18, pady=16)
        tarjeta.pack(fill="x", padx=24, pady=(12, 8))
        portada = tk.Canvas(tarjeta, width=76, height=76, bg=TARJETA, highlightthickness=0)
        portada.pack(side="left")
        portada.create_rectangle(0, 0, 76, 76, fill=ACENTO_OSCURO, outline="")
        portada.create_line(33, 52, 33, 22, 53, 17, 53, 47, fill=ACENTO, width=4)
        portada.create_oval(21, 45, 35, 57, fill=ACENTO, outline="")
        portada.create_oval(41, 40, 55, 52, fill=ACENTO, outline="")
        datos = tk.Frame(tarjeta, bg=TARJETA, padx=16)
        datos.pack(side="left", fill="x", expand=True)
        self._etiqueta(datos, "AHORA SUENA", 9, TEXTO_TENUE, negrita=True).pack(anchor="w")
        self.lbl_titulo = self._etiqueta(datos, "Ninguna canción seleccionada", 17,
                                         negrita=True, anchor="w")
        self.lbl_titulo.pack(anchor="w", fill="x")
        self.lbl_detalle = self._etiqueta(datos, "Abre una carpeta para comenzar", 10,
                                          TEXTO_SECUNDARIO)
        self.lbl_detalle.pack(anchor="w")

        # h) Barra de progreso con tiempo transcurrido y duración total
        progreso = tk.Frame(self.raiz, bg=FONDO, padx=24)
        progreso.pack(fill="x", pady=(8, 0))
        self.barra = BarraDeslizable(progreso, self._saltar_a_fraccion)
        self.barra.pack(fill="x")
        tiempos = tk.Frame(progreso, bg=FONDO)
        tiempos.pack(fill="x")
        self.lbl_transcurrido = self._etiqueta(tiempos, "00:00", 10, TEXTO_SECUNDARIO)
        self.lbl_transcurrido.pack(side="left", padx=4)
        self.lbl_total = self._etiqueta(tiempos, "00:00", 10, TEXTO_SECUNDARIO)
        self.lbl_total.pack(side="right", padx=4)

        # c) y f) Botones de control con su nombre debajo
        controles = tk.Frame(self.raiz, bg=FONDO)
        controles.pack(pady=(6, 4))
        botones = [
            ("anterior", "Anterior", self.retroceder, 46),
            ("devolver", "-10 s", self.devolver, 46),
            ("reproducir", "Reproducir", self.reproducir, 62),
            ("pausa", "Pausa", self.pausar, 46),
            ("detener", "Detener", self.detener, 46),
            ("avanzar", "+10 s", self.avanzar, 46),
            ("siguiente", "Siguiente", self.adelantar, 46),
        ]
        for columna, (icono, texto, funcion, tamano) in enumerate(botones):
            BotonIcono(controles, icono, funcion, tamano, principal=(icono == "reproducir")
                       ).grid(row=0, column=columna, padx=9)
            self._etiqueta(controles, texto, 9, TEXTO_SECUNDARIO).grid(row=1, column=columna)

        # g) Control de volumen
        volumen = tk.Frame(self.raiz, bg=FONDO)
        volumen.pack(pady=(4, 10))
        self._etiqueta(volumen, "Volumen", 10, TEXTO_SECUNDARIO).pack(side="left", padx=(0, 10))
        self.barra_volumen = BarraDeslizable(volumen, lambda f: self.cambiar_volumen(f * 100),
                                             ancho=240, continuo=True)
        self.barra_volumen.pack(side="left")
        self.lbl_volumen = self._etiqueta(volumen, f"{VOLUMEN_INICIAL} %", 10,
                                          TEXTO_SECUNDARIO, width=5)
        self.lbl_volumen.pack(side="left", padx=(8, 0))
        self.barra_volumen.fijar(VOLUMEN_INICIAL / 100)

        # Barra de estado (se coloca antes de la lista para reservar su espacio)
        self.lbl_estado = self._etiqueta(self.raiz, "", 9, TEXTO_TENUE, anchor="w", padx=24, pady=6)
        self.lbl_estado.configure(bg=TARJETA)
        self.lbl_estado.pack(fill="x", side="bottom")
        self._mostrar_estado("Detenido")

        # e) Lista de reproducción (número, título y duración)
        marco_lista = tk.Frame(self.raiz, bg=TARJETA, padx=8, pady=8)
        marco_lista.pack(fill="both", expand=True, padx=24, pady=(0, 10))
        self.lista = ttk.Treeview(marco_lista, columns=("num", "titulo", "duracion"),
                                  show="headings", style="Lista.Treeview", selectmode="browse")
        for columna, texto, ancho, ancla in (("num", "#", 44, "center"),
                                             ("titulo", "TÍTULO", 420, "w"),
                                             ("duracion", "DURACIÓN", 90, "e")):
            self.lista.heading(columna, text=texto, anchor=ancla)
            self.lista.column(columna, width=ancho, anchor=ancla, stretch=(columna == "titulo"))
        self.lista.tag_configure("sonando", foreground=ACENTO)
        desplazamiento = ttk.Scrollbar(marco_lista, orient="vertical", command=self.lista.yview,
                                       style="Oscuro.Vertical.TScrollbar")
        self.lista.configure(yscrollcommand=desplazamiento.set)
        self.lista.pack(side="left", fill="both", expand=True)
        desplazamiento.pack(side="right", fill="y")
        self.lista.bind("<Double-1>", lambda e: self.reproducir_seleccion())
        self.lista.bind("<<TreeviewSelect>>", self._al_seleccionar)


    # -----------------------------------------------------------------------
    # e) Carga de canciones desde una carpeta (os + tkinter.filedialog)
    # -----------------------------------------------------------------------
    def abrir_carpeta(self):
        carpeta = filedialog.askdirectory(title="Selecciona la carpeta con tus canciones",
                                          initialdir=self.carpeta or os.path.expanduser("~"))
        if carpeta:
            self.cargar_canciones(carpeta)

    def cargar_canciones(self, carpeta):
        """Lee con os.listdir los archivos de audio y los muestra en la lista."""
        self.detener()
        nombres = sorted(
            (n for n in os.listdir(carpeta)
             if n.lower().endswith(FORMATOS) and os.path.isfile(os.path.join(carpeta, n))),
            key=str.lower,
        )
        self.carpeta, self.indice = carpeta, -1
        self.canciones = []
        for nombre in nombres:
            ruta = os.path.join(carpeta, nombre)
            self.canciones.append({"nombre": nombre, "titulo": os.path.splitext(nombre)[0],
                                   "ruta": ruta, "duracion": duracion_archivo(ruta)})

        self.lista.delete(*self.lista.get_children())
        for i, cancion in enumerate(self.canciones):
            self.lista.insert("", "end", iid=str(i), values=(
                f"{i + 1:02d}", cancion["titulo"], formato_tiempo(cancion["duracion"])))

        ruta_corta = carpeta if len(carpeta) <= 70 else "..." + carpeta[-67:]
        self.lbl_carpeta.config(text=f"{ruta_corta}   ·   {len(nombres)} canciones")
        if self.canciones:
            self._seleccionar(0)
            self._mostrar_cancion(0)
            self._mostrar_estado("Carpeta cargada")
        else:
            self._mostrar_cancion(-1)
            messagebox.showwarning("Sin canciones", "La carpeta no contiene archivos .mp3, .ogg ni .wav.")

    # -----------------------------------------------------------------------
    # c) Funciones de reproducción
    # -----------------------------------------------------------------------
    def reproducir(self):
        """Inicia la canción seleccionada o continúa desde donde se pausó."""
        if not self.canciones:
            messagebox.showinfo("Reproductor", "Primero abre una carpeta con canciones.")
            return
        seleccion = self._indice_seleccionado()
        misma = seleccion is None or seleccion == self.indice
        if self.estado == "pausado" and misma:
            mixer.music.unpause()
            self.estado = "reproduciendo"
            self._mostrar_estado("Reproduciendo")
        elif self.estado == "detenido" or not misma:
            self._reproducir_indice(seleccion if seleccion is not None else max(self.indice, 0))

    def reproducir_seleccion(self):
        seleccion = self._indice_seleccionado()
        if seleccion is not None:
            self._reproducir_indice(seleccion)

    def pausar(self):
        """Pausa la canción actual; si ya está en pausa, la reanuda."""
        if self.estado == "reproduciendo":
            mixer.music.pause()
            self.estado = "pausado"
            self._mostrar_estado("En pausa")
        elif self.estado == "pausado":
            mixer.music.unpause()
            self.estado = "reproduciendo"
            self._mostrar_estado("Reproduciendo")

    def alternar(self):
        """Barra espaciadora: reproduce o pausa."""
        if self.estado == "reproduciendo":
            self.pausar()
        else:
            self.reproducir()

    def detener(self):
        """Detiene la reproducción y regresa al principio de la canción."""
        mixer.music.stop()
        self.estado, self.inicio = "detenido", 0.0
        self._pintar_tiempo(0.0)
        self._mostrar_estado("Detenido")

    def adelantar(self):
        """Salta a la siguiente canción (al final de la lista vuelve a la primera)."""
        if self.canciones:
            self._reproducir_indice((self.indice + 1) % len(self.canciones))

    def retroceder(self):
        """Salta a la canción anterior."""
        if self.canciones:
            self._reproducir_indice((self.indice - 1) % len(self.canciones))

    def avanzar(self):
        """Avanza SALTO_SEGUNDOS dentro de la canción."""
        self._saltar_a(self._posicion() + SALTO_SEGUNDOS)

    def devolver(self):
        """Regresa SALTO_SEGUNDOS dentro de la canción."""
        self._saltar_a(self._posicion() - SALTO_SEGUNDOS)

    # -----------------------------------------------------------------------
    # g) Volumen
    # -----------------------------------------------------------------------
    def cambiar_volumen(self, valor):
        """El control va de 0 a 100; pygame usa de 0.0 a 1.0."""
        nivel = int(float(valor))
        mixer.music.set_volume(nivel / 100)
        self.lbl_volumen.config(text=f"{nivel} %")

    # -----------------------------------------------------------------------
    # Funciones auxiliares
    # -----------------------------------------------------------------------
    def _reproducir_indice(self, indice):
        cancion = self.canciones[indice]
        try:
            mixer.music.load(cancion["ruta"])
            mixer.music.play()
        except pygame.error as error:
            messagebox.showerror("Error", f"No se pudo reproducir el archivo:\n{error}")
            return
        if not cancion["duracion"]:                     # respaldo si no se pudo leer antes
            cancion["duracion"] = duracion_archivo(cancion["ruta"])
            self.lista.set(str(indice), "duracion", formato_tiempo(cancion["duracion"]))
        self.indice, self.estado, self.inicio = indice, "reproduciendo", 0.0
        self._seleccionar(indice)
        self._mostrar_cancion(indice)
        self._mostrar_estado("Reproduciendo")

    def _saltar_a(self, segundos):
        """Reinicia la canción desde el segundo indicado, respetando la pausa."""
        if self.estado == "detenido" or self.indice < 0:
            return
        duracion = self.canciones[self.indice]["duracion"]
        segundos = max(0.0, min(segundos, duracion - 1 if duracion > 1 else segundos))
        estaba_en_pausa = self.estado == "pausado"
        try:
            mixer.music.play(start=segundos)
            self.inicio = segundos
        except pygame.error:                            # algunos .wav no permiten saltar
            mixer.music.play()
            self.inicio = 0.0
        self.estado = "reproduciendo"
        if estaba_en_pausa:
            self.pausar()
        self._pintar_tiempo(self.inicio)

    def _saltar_a_fraccion(self, fraccion):
        if self.indice >= 0:
            self._saltar_a(fraccion * self.canciones[self.indice]["duracion"])

    def _posicion(self):
        if self.estado == "detenido":
            return 0.0
        return self.inicio + max(mixer.music.get_pos(), 0) / 1000

    def _indice_seleccionado(self):
        seleccion = self.lista.selection()
        return int(seleccion[0]) if seleccion else None

    def _seleccionar(self, indice):
        self.lista.selection_set(str(indice))
        self.lista.see(str(indice))

    def _al_seleccionar(self, _evento=None):
        """Con la música detenida, la tarjeta muestra la canción seleccionada."""
        seleccion = self._indice_seleccionado()
        if seleccion is not None and self.estado == "detenido":
            self.indice = seleccion
            self._mostrar_cancion(seleccion)

    def _mostrar_cancion(self, indice):
        """d) Muestra el título de la canción y marca su fila en la lista."""
        for fila in self.lista.tag_has("sonando"):
            self.lista.item(fila, tags=())
            self.lista.set(fila, "num", f"{int(fila) + 1:02d}")
        if indice < 0:
            self.lbl_titulo.config(text="Ninguna canción seleccionada")
            self.lbl_detalle.config(text="Abre una carpeta para comenzar")
            self.lbl_total.config(text="00:00")
            return
        cancion = self.canciones[indice]
        extension = os.path.splitext(cancion["nombre"])[1].upper().lstrip(".")
        self.lbl_titulo.config(text=cancion["titulo"])
        self.lbl_detalle.config(text=f"Pista {indice + 1} de {len(self.canciones)}   ·   {extension}")
        self.lbl_total.config(text=formato_tiempo(cancion["duracion"]))
        self.lista.item(str(indice), tags=("sonando",))
        self.lista.set(str(indice), "num", "▶")
        self._pintar_tiempo(0.0)

    def _pintar_tiempo(self, posicion):
        duracion = self.canciones[self.indice]["duracion"] if self.indice >= 0 else 0
        posicion = min(posicion, duracion) if duracion else posicion
        self.lbl_transcurrido.config(text=formato_tiempo(posicion))
        self.barra.fijar(posicion / duracion if duracion else 0.0)

    def _mostrar_estado(self, texto):
        atajos = "Espacio: reproducir/pausa   ·   ← →: -10 s / +10 s"
        self.lbl_estado.config(text=f"Estado: {texto}      {atajos}")

    # -----------------------------------------------------------------------
    # h) Actualización periódica del tiempo
    # -----------------------------------------------------------------------
    def _actualizar_tiempo(self):
        if self.estado == "reproduciendo":
            if mixer.music.get_busy():
                self._pintar_tiempo(self._posicion())
            elif self.indice < len(self.canciones) - 1:   # terminó: pasa a la siguiente
                self.adelantar()
            else:                                          # era la última: se detiene
                self.detener()
        self.raiz.after(INTERVALO_MS, self._actualizar_tiempo)

    def cerrar(self):
        mixer.music.stop()
        mixer.quit()
        self.raiz.destroy()


if __name__ == "__main__":
    ventana = tk.Tk()
    ReproductorMusica(ventana)
    ventana.mainloop()
