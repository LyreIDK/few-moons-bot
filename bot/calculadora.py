import ast
import math
import operator
import re

from .errores import DivisionEntreCero, TipoEntradaIncorrecto, NumeroMuyGrande, OperacionInvalida

LARGO = 200
DIGITOS = 100

BINARIOS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow
}

UNARIO = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg
}

def calcular(expresion: str):
    texto = _normalizar(expresion)

    if not texto:
        raise OperacionInvalida
    if len(texto) > LARGO:
        raise NumeroMuyGrande

    try:
        arbol = ast.parse(texto, mode='eval')
        return _evaluar(arbol.body)
    except ZeroDivisionError:
        raise DivisionEntreCero from None
    except OverflowError:
        raise NumeroMuyGrande from None
    except (SyntaxError, RecursionError):
        raise OperacionInvalida from None
    except ValueError:
        raise TipoEntradaIncorrecto from None

def formatear(numero: int|float):
    if isinstance(numero, int):
        return str(numero)
    return f"{numero:.10g}"

def _normalizar(texto: str):
    
    texto = texto.strip().replace("^", "**").replace("x", "*").replace("÷", "/").replace(",", ".")
    texto = re.sub(r"(?<= [\d)])\s*[xX]\s*(?=[\d(])", "*", texto)
    texto = re.sub(r"(?<=\d), (?=\d),", ".", texto)

    return re.sub(r"(?<![\d.])0+(?=\d)", "", texto)

def _evaluar(nodo: ast.AST):

    if isinstance(nodo, ast.Constant) and type(nodo.value) in (int, float):
        return _validar(nodo.value)

    if isinstance(nodo, ast.UnaryOp) and type(nodo.op) in UNARIO:
        return UNARIO[type(nodo.op)](_evaluar(nodo.operand))

    if isinstance(nodo, ast.BinOp) and type(nodo.op) in BINARIOS:
        a, b = _evaluar(nodo.left), _evaluar(nodo.right)
        if isinstance(nodo.op, ast.Pow) and a != 0 and b * math.log10(abs(a)) > DIGITOS:
            raise NumeroMuyGrande
        return _validar(BINARIOS[type(nodo.op)](a,b))
    raise TipoEntradaIncorrecto

def _validar(valor):
    if isinstance(valor, complex):
        raise OperacionInvalida
    if abs(valor) > 10 ** DIGITOS:
        raise NumeroMuyGrande
    return valor