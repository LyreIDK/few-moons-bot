import unittest

from bot.calculadora import calcular, formatear
from bot.errores import DivisionEntreCero, NumeroMuyGrande, OperacionInvalida, TipoEntradaIncorrecto

class TestCalculadora(unittest.TestCase):

    def test_operaciones(self):
        casos = {"2+3*4": 14, "(2+3)*4": 20, "3x4": 12, "2^10": 1024,
                 "-5+2": -3, "1,5*2": 3.0, "10÷4": 2.5, "007+1": 8}

        for texto, esperado in casos.items():
            with self.subTest(texto):
                self.assertEqual(calcular(texto), esperado)
            self.assertEqual(formatear(calcular("0.1+0.2")), "0.3")

    def test_errores(self):
        casos = {
            DivisionEntreCero: ["1/0", "5%0", "4/(2-2)", "0^-1"],
            NumeroMuyGrande: ["9^9^9", "10**101"],
            TipoEntradaIncorrecto: ["hola", "__import__('os')", "True+1"],
            OperacionInvalida: ["2+", ""]
        }
        for error, textos in casos.items():
            for texto in textos:
                with self.subTest(texto), self.assertRaises(error):
                    calcular(texto)


if __name__ == "__main__":
    unittest.main()

    probar = TestCalculadora()
    probar.test_operaciones
    probar.test_errores