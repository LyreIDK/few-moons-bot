from functools import lru_cache

from .partida import Disparo, RondaIniciada, Suceso, turno_tras_disparo

AGRESIVIDAD = 0.01   
REMATE = 0.05        
VALOR_TURNO = 1.15   


class MemoriaBot:
    

    def __init__(self):
        self.normales = 0
        self.penalizaciones = 0

    def observar(self, suceso: Suceso) -> None:
        if isinstance(suceso, RondaIniciada):
            self.normales = suceso.normales
            self.penalizaciones = suceso.penalizaciones
        elif isinstance(suceso, Disparo):
            if suceso.penalizacion:
                self.penalizaciones -= 1
            else:
                self.normales -= 1


def elegir_objetivo(memoria: MemoriaBot, vidas: tuple[int, ...], asiento: int) -> int:

    @lru_cache(maxsize=None)
    def valor(normales: int, penal: int, v: tuple[int, ...], turno: int) -> tuple[float, ...]:
        activos = sum(1 for x in v if x > 0)
        if activos == 1:
            return tuple(float(x > 0) for x in v)
        if normales + penal == 0:
            pesos = [x ** 1.5 if x > 0 else 0.0 for x in v]
            pesos[turno] *= VALOR_TURNO
            total = sum(pesos)
            return tuple(p / total for p in pesos)
        opciones = [resultado(normales, penal, v, turno, t) for t in objetivos(v, turno)]
        return max(opciones, key=lambda u: u[turno])

    def resultado(normales, penal, v, turno, objetivo) -> tuple[float, ...]:
        total = normales + penal
        esperado = [0.0] * len(v)
        for es_penal, cantidad in ((True, penal), (False, normales)):
            if not cantidad:
                continue
            nuevas = list(v)
            if es_penal:
                nuevas[objetivo] -= 1
            nuevas_t = tuple(nuevas)
            
            proximo = (turno_tras_disparo(nuevas_t, turno, objetivo, es_penal)
                       if sum(x > 0 for x in nuevas_t) > 1 else turno)
            rama = valor(normales - (not es_penal), penal - es_penal, nuevas_t, proximo)
            for i, x in enumerate(rama):
                esperado[i] += x * cantidad / total
        return tuple(esperado)

    def objetivos(v, turno) -> list[int]:
        rivales = sorted((i for i, x in enumerate(v) if x > 0 and i != turno), key=v.__getitem__)
        return rivales + [turno]  

    def puntuacion(objetivo: int) -> float:
        u = resultado(memoria.normales, memoria.penalizaciones, vidas, asiento, objetivo)
        if objetivo == asiento:
            return u[asiento]
        letal = 0.0
        if vidas[objetivo] == 1:
            letal = memoria.penalizaciones / (memoria.normales + memoria.penalizaciones)
        return u[asiento] + AGRESIVIDAD + REMATE * letal

    return max(objetivos(vidas, asiento), key=puntuacion)
