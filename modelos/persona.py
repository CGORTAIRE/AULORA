"""Abstracción común para las personas del sistema AULORA."""
from abc import ABC, abstractmethod


class Persona(ABC):
    """Clase abstracta que concentra los datos y reglas comunes."""

    def __init__(self, identificador, cedula, nombre, apellido):
        self.__identificador = identificador
        self.__cedula = cedula
        self.nombre = nombre
        self.apellido = apellido

    @property
    def identificador(self):
        return self.__identificador

    @property
    def cedula(self):
        return self.__cedula

    @property
    def nombre(self):
        return self.__nombre

    @nombre.setter
    def nombre(self, valor):
        if not valor or not valor.strip():
            raise ValueError("El nombre no puede estar vacío")
        self.__nombre = valor.strip()

    @property
    def apellido(self):
        return self.__apellido

    @apellido.setter
    def apellido(self, valor):
        if not valor or not valor.strip():
            raise ValueError("El apellido no puede estar vacío")
        self.__apellido = valor.strip()

    @abstractmethod
    def registrar(self):
        """Cada tipo concreto define cómo se registra."""
        raise NotImplementedError
