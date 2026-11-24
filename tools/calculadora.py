import re

class IsStr(Exception):
    pass

class Calculadora:
    def __init__(self):
        pass
        
    def _verificarEntrada(self, entrada):
        if entrada is None:
            return True
        return False

    def _verificarTipoDato(self, entrada):
        try:
            if entrada not in "+-/*.":
                float(entrada)
            return True
        except:
            return False
        

# FUNCION PARA LAS OPERACIONES DE SUMA Y RESTA
 
    def _sumarResta(self, temporal, clear, digits, i):

        if "".join(re.split(r'[-+]+', temporal)).isdigit():
            digits.append(float(temporal))
        temporal = clear[i]
        return (temporal, clear, digits)
            
#FUNCION PARA LA OPERACION DE MULTIPLICACION

    def _multiplicar(self, temporal, clear, digits, i):

        if "".join(re.split(r'[-+.]+', temporal)).isdigit():
            digits.append(float(temporal))
        if digits:
            paso = True
            quitar = digits.pop()
            digits.append(quitar*float(clear[i+1]))
            temporal = ""

        return (temporal, clear, digits, paso)

# FUNCION PARA LA DIVISION

    def _dividir(self, temporal, clear, digits, i):

        if "".join(re.split(r'[-+]+', temporal)).isdigit():
            digits.append(float(temporal))
        if digits:
            paso = True
            quitar = digits.pop()
            digits.append(quitar/float(clear[i+1]))
            temporal = ""

        return (temporal, clear, digits, paso)     
           

# CALCULADORA

    def calculadora(self, entrada):

        if self._verificarEntrada(entrada):
            return 

        clear = entrada.replace(" ", "")

        digits = []
        temporal = ""

        paso = False

        try:
            for i in range(len(clear)):
                if not self._verificarTipoDato(clear[i]):
                    temporal = clear[i]
                    raise IsStr('Tipo de entrada String. Solo se aceptan Flotantes o Enteros')

                if paso:
                    paso = False
                    continue

                if clear[i] in "-+":
                    temporal, clear, digits = self._sumarResta(temporal, clear, digits, i)
                    continue

                if clear[i] == "/":
                    temporal, clear, digits, paso = self._dividir(temporal, clear, digits, i)
                    continue

                if clear[i] == "*":
                    (temporal, clear, digits, paso) = self._multiplicar(temporal, clear, digits, i)
                    continue
                        

                if clear[i].isdigit() or clear[i] in ",.":
                    temporal = temporal+clear[i]
                    continue

            if "".join(re.split(r'[-/*+.]+', temporal)).isdigit():
                digits.append(float(temporal))

            return(sum(digits))

        
        except IsStr as tipo_dato:
            return (f'{tipo_dato}\nValor Ingresado Erroneo: {temporal}')

        except ValueError as error:
            return (f'{error}')

        except ZeroDivisionError as zero_division:
            return (f'{zero_division}.\nIntentaste dividir entre 0')




a = Calculadora()

print(a.calculadora("1/a"))
