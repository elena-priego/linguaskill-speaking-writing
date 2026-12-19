# -*- coding: utf-8 -*-
"""Descarga el modelo de Whisper a la carpeta modelos/ del proyecto (uso: python herramientas/descargar_modelo.py small)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from speaking.analisis import cargar_modelo
nombre = sys.argv[1] if len(sys.argv) > 1 else "small"
cargar_modelo(nombre, print)
print("Modelo '%s' listo en la carpeta modelos/." % nombre)
