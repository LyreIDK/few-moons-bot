
class Errores(Exception):
    clave = "errores"

class DivisionEntreCero(Errores):
    clave = "zero_division"

class TipoEntradaIncorrecto(Errores):
    clave = "error_entrada"


class NumeroMuyGrande(Errores):
    clave = "numero_muy_grande"

