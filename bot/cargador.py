import json
import random
from pathlib import Path

CLAVES = (
    "error_general", "error_entrada", "zero_division", "vacias", "sin_sentido", "operacion_invalida",
    "numero_muy_grande", "argumentos_invalidos", "resultado"
)

class Respuestas:
    def __init__(self, ruta: Path, claves: tuple[str, ...] = CLAVES):
        self.ruta = ruta
        self.claves = claves
        self._datos = {}
        self.cargar()

    def cargar(self):

        respuestas = json.loads(self.ruta.read_text(encoding="utf-8"))

        if not isinstance(respuestas, dict):
            raise ValueError("El json de respuestas debe ser un diccionario tipo {clave: [respuestas]}")

        datos = {}

        for clave, valor in respuestas.items():
            frases = [valor] if isinstance(valor, str) else valor

            if (not isinstance(frases, list) or not frases
                or not all(isinstance(f, str) and f.strip() for f in frases)):

                raise ValueError(f"'{clave}' debe de ser un texto")
            datos[clave] = frases

        faltan = [c for c in self.claves if c not in datos]

        if faltan:
            raise ValueError(f"Faltan claves en el json de respuestas: {', '.join(faltan)}")
        self._datos = datos


    def obtener(self, clave, **valores: object):

        texto = random.choice(self._datos.get(clave) or self._datos["error_general"])

        for nombre, valor in valores.items():
            texto = texto.replace("{" + nombre + "}", str(valor))
        return texto[:2000]