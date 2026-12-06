# Reproductor de música en Python

Aplicación de escritorio para reproducir música, desarrollada para el **Proyecto integrador, etapa 2: Algoritmos en Inteligencia Artificial**.

Usa **tkinter** (interfaz gráfica y `filedialog`), **pygame.mixer** (reproducción de audio) y **os** (lectura de la carpeta de canciones). De forma opcional usa **mutagen** para conocer la duración de cada canción sin decodificar el archivo completo.

## Funciones

| Control | Qué hace |
| --- | --- |
| Abrir carpeta... | Abre el cuadro de diálogo `filedialog.askdirectory` y carga los `.mp3`, `.ogg` y `.wav` de la carpeta con `os.listdir` |
| Reproducir | Inicia la canción seleccionada o continúa desde donde se pausó |
| Pausa | Pausa la canción; si ya está en pausa, la reanuda |
| Detener | Detiene la reproducción y regresa al inicio de la canción |
| Anterior / Siguiente | Cambia a la canción anterior o siguiente (al llegar al extremo da la vuelta) |
| -10 s / +10 s | Retrocede o avanza 10 segundos dentro de la canción |
| Barra de progreso | Muestra el avance; con un clic o arrastrándola se salta a otro punto |
| Volumen | Control deslizante de 0 a 100 % |
| Lista | Número, título y duración de cada canción; doble clic para reproducir |

Atajos de teclado: **Espacio** reproduce o pausa; **flecha izquierda/derecha** retrocede o avanza 10 s. Al terminar una canción pasa sola a la siguiente y se detiene al final de la lista.

## Requisitos

- Windows 10 u 11 (también funciona en macOS y Linux).
- Python 3.10 o superior, descargado de python.org (incluye tkinter).
- `pygame-ce` y `mutagen` (se instalan con `requirements.txt`).

> Se usa **pygame-ce**, la edición comunitaria de pygame, porque tiene instaladores para Python 3.14. Se importa igual (`import pygame`, `pygame.mixer`). No instales `pygame` y `pygame-ce` al mismo tiempo.

## Instalación (Windows, PowerShell)

```powershell
git clone https://github.com/iramloya/reproductor-musica.git
cd reproductor-musica
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Uso

1. Copia tus canciones en la carpeta `musica/` (o elige otra con **Abrir carpeta...**).
2. Ejecuta:

   ```powershell
   python reproductor.py
   ```

## Pruebas automáticas

```powershell
python -m unittest -v test_reproductor
```

Las pruebas crean archivos `.wav` temporales y usan un controlador de audio simulado, por lo que no necesitan bocinas.

## Estructura

```
reproductor-musica/
├── reproductor.py         # Aplicación
├── test_reproductor.py    # Pruebas automáticas (unittest)
├── requirements.txt       # Dependencias
├── README.md
├── .gitignore
└── musica/                # Canciones (no se suben al repositorio)
```

## Ramas

- `main`: versión estable.
- `desarrollo`: rama de trabajo; los cambios se integran a `main` mediante un Pull Request.

## Autores

Equipo 8: Rafael Laguna, Rafael Leal, Juan Pablo Loera y Jesús Iram Loya. Algoritmos y complejidad computacional, Universidad del Valle de México, 2026.
