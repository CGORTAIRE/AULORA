"""Persistencia local; utilizar exclusivamente archivos pickle de confianza."""
import os
import pickle
from tempfile import NamedTemporaryFile


class AlmacenLocal:
    @staticmethod
    def cargar(ruta):
        with ruta.open('rb') as archivo:
            datos = pickle.load(archivo)
        if not isinstance(datos, dict):
            raise ValueError('Formato de datos inválido.')
        return datos

    @staticmethod
    def guardar(ruta, datos):
        ruta.parent.mkdir(parents=True, exist_ok=True)
        temporal = None
        try:
            with NamedTemporaryFile(mode='wb', dir=ruta.parent, delete=False) as archivo:
                temporal = archivo.name
                pickle.dump(datos, archivo)
                archivo.flush()
                os.fsync(archivo.fileno())
            os.replace(temporal, ruta)
        finally:
            if temporal is not None and os.path.exists(temporal):
                os.unlink(temporal)
