
class Errores(Exception):
    clave = "error_general"

class DivisionEntreCero(Errores):
    clave = "zero_division"

class TipoEntradaIncorrecto(Errores):
    clave = "error_entrada"


class NumeroMuyGrande(Errores):
    clave = "numero_muy_grande"

class OperacionInvalida(Errores):
    clave = "operacion_invalida"
