import asyncio
import inspect
import random
import unittest

from bot.errores import Errores
from bot.ruleta import estrategia
from bot.ruleta.azar import MAX_EVENTOS, MIN_EVENTOS, Recamara
from bot.ruleta.controlador import INACTIVIDAD, GestorPartidas
from bot.ruleta.errores import (AccionCaducada, FaltanJugadores, NoEsTuTurno, NoParticipa,
                                ObjetivoInvalido, PartidaEnCurso, PartidaInexistente,
                                PartidaLlena, SoloCreador, YaParticipa)
from bot.ruleta.jugador import Jugador
from bot.ruleta.partida import Disparo, Eliminacion, Partida, RondaIniciada, Victoria

N, P = False, True  


class RecamaraFija(Recamara):
    

    def __init__(self, *rondas):
        super().__init__()
        self.rondas = list(rondas)

    def cargar(self):
        ronda = self.rondas.pop(0) if self.rondas else [N, N, P]
        self._eventos = list(reversed(ronda))
        return ronda.count(N), ronda.count(P)


def crear(cantidad=3, *rondas, vidas=None):
    jugadores = [Jugador(i, f"J{i}") for i in range(1, cantidad + 1)]
    for jugador, valor in zip(jugadores, vidas or []):
        jugador.vidas = valor
    partida = Partida(jugadores, RecamaraFija(*rondas))
    partida.iniciar()
    return partida


def memoria(normales, penalizaciones):
    m = estrategia.MemoriaBot()
    m.observar(RondaIniciada(1, normales, penalizaciones))
    return m


class TestRecamara(unittest.TestCase):

    def test_generacion_y_consumo(self):
        recamara = Recamara(random.Random(1))
        for _ in range(500):
            normales, penal = recamara.cargar()
            self.assertTrue(MIN_EVENTOS <= normales + penal <= MAX_EVENTOS)
            self.assertTrue(normales >= 1 and penal >= 1)
            eventos = [recamara.consumir() for _ in range(normales + penal)]
            self.assertEqual(eventos.count(True), penal)
            self.assertTrue(recamara.vacia)
        with self.assertRaises(IndexError):
            recamara.consumir()

    def test_distribucion_varia(self):
        recamara = Recamara(random.Random(2))
        self.assertGreater(len({recamara.cargar() for _ in range(300)}), 20)


class TestPartida(unittest.TestCase):

    def test_participantes(self):
        partida = crear(4)
        self.assertEqual(partida.vidas, (3, 3, 3, 3))
        for cantidad in (1, 5):
            with self.assertRaises(FaltanJugadores):
                Partida([Jugador(i, "x") for i in range(cantidad)])

    def test_propio_normal_conserva_turno_tambien_al_recargar(self):
        partida = crear(3, [N], [N, P])
        sucesos = partida.disparar(1, 1)
        self.assertIsInstance(sucesos[-1], RondaIniciada)
        self.assertEqual((partida.ronda, partida.actual.id), (2, 1))

    def test_propio_penalizado_pasa_al_siguiente(self):
        partida = crear(3, [P, N])
        partida.disparar(1, 1)
        self.assertEqual((partida.vidas, partida.actual.id), ((2, 3, 3), 2))

    def test_disparo_a_otro_pasa_al_objetivo(self):
        for evento in (N, P):
            partida = crear(3, [evento, N])
            partida.disparar(1, 3)
            self.assertEqual(partida.actual.id, 3)

    def test_objetivo_eliminado_sigue_desde_su_posicion(self):
        partida = crear(4, [P, N], vidas=[3, 3, 1, 3])
        sucesos = partida.disparar(1, 3)
        self.assertIn(Eliminacion(3), sucesos)
        self.assertEqual(partida.actual.id, 4)

    def test_autoeliminacion_sigue_desde_su_posicion(self):
        partida = crear(3, [P, N], vidas=[1, 3, 3])
        partida.disparar(1, 1)
        self.assertEqual(partida.actual.id, 2)

    def test_rotacion_salta_eliminados_y_da_la_vuelta(self):
        partida = crear(4, [N, P, N], vidas=[3, 3, 3, 0])
        partida.disparar(1, 3)
        partida.disparar(3, 3)  
        self.assertEqual(partida.actual.id, 1)

    def test_no_se_puede_apuntar_a_un_eliminado_ni_jugar_fuera_de_turno(self):
        partida = crear(3, vidas=[3, 0, 3])
        with self.assertRaises(ObjetivoInvalido):
            partida.disparar(1, 2)
        with self.assertRaises(NoEsTuTurno):
            partida.disparar(3, 1)
        with self.assertRaises(NoParticipa):
            partida.disparar(1, 99)

    def test_victoria_sin_recargar(self):
        partida = crear(2, [P], vidas=[3, 1])
        sucesos = partida.disparar(1, 2)
        self.assertEqual(sucesos[-1], Victoria(1))
        self.assertEqual(partida.ronda, 1)
        with self.assertRaises(PartidaInexistente):
            partida.disparar(1, 1)

    def test_abandono(self):
        partida = crear(4)
        partida.abandonar(3)  
        self.assertEqual(partida.actual.id, 1)
        partida.abandonar(1)  
        self.assertEqual(partida.actual.id, 2)
        with self.assertRaises(NoParticipa):
            partida.abandonar(1)
        self.assertEqual(partida.abandonar(4)[-1], Victoria(2))

    def test_partidas_aleatorias_terminan_y_no_rompen_el_turno(self):
        rng = random.Random(3)
        for _ in range(300):
            jugadores = [Jugador(i, "x") for i in range(rng.randint(2, 4))]
            partida = Partida(jugadores, Recamara(rng))
            partida.iniciar()
            for _ in range(500):
                if partida.terminada:
                    break
                self.assertTrue(partida.actual.activo)
                partida.disparar(partida.actual.id, rng.choice(partida.activos).id)
            self.assertTrue(partida.terminada)


class TestEstrategia(unittest.TestCase):

    def test_certezas(self):
        self.assertEqual(estrategia.elegir_objetivo(memoria(3, 0), (3, 3), 0), 0)
        self.assertEqual(estrategia.elegir_objetivo(memoria(0, 3), (3, 3), 0), 1)

    def test_busca_la_eliminacion_segura_y_probable(self):
        self.assertEqual(estrategia.elegir_objetivo(memoria(0, 1), (1, 1, 0), 0), 1)
        self.assertEqual(estrategia.elegir_objetivo(memoria(1, 1), (3, 1), 0), 1)

    def test_nunca_apunta_a_eliminados(self):
        rng = random.Random(4)
        for _ in range(200):
            vidas = tuple(rng.randint(0, 3) for _ in range(4))
            vivos = [i for i, v in enumerate(vidas) if v]
            if len(vivos) < 2:
                continue
            m = memoria(rng.randint(0, 4), rng.randint(1, 4))
            self.assertIn(estrategia.elegir_objetivo(m, vidas, rng.choice(vivos)), vivos)

    def test_memoria_solo_con_sucesos_publicos(self):
        m = memoria(2, 2)
        m.observar(Disparo(1, 2, True))
        m.observar(Disparo(2, 2, False))
        self.assertEqual((m.normales, m.penalizaciones), (1, 1))
        self.assertNotIn("Recamara", inspect.getsource(estrategia))

    def test_la_decision_no_depende_del_orden_oculto(self):
        elecciones = set()
        for orden in ([N, P, P], [P, N, P], [P, P, N]):
            gestor = GestorPartidas(crear_recamara=lambda: RecamaraFija(orden))
            sesion = gestor.crear(100, "Bot")
            sesion.jugadores[0].es_bot = True
            gestor.unir(sesion.id, 1, "Ana")
            gestor.iniciar(sesion.id, 100)
            elecciones.add(gestor.decidir_bot(sesion.id))
        self.assertEqual(len(elecciones), 1)


class TestGestor(unittest.TestCase):

    def setUp(self):
        self.ahora = 0.0
        self.gestor = GestorPartidas(reloj=lambda: self.ahora,
                                     crear_recamara=lambda: RecamaraFija([N, P, N]))

    def partida(self, creador=1, rival=2):
        sesion = self.gestor.crear(creador, "A")
        self.gestor.unir(sesion.id, rival, "B")
        self.gestor.iniciar(sesion.id, creador)
        return sesion

    def test_varias_partidas_independientes(self):
        a, b = self.partida(), self.partida()
        self.assertNotEqual(a.id, b.id)
        self.gestor.disparar(a.id, 1, 2, 0)
        self.assertEqual((a.partida.actual.id, b.partida.actual.id), (2, 1))
        self.assertEqual((a.memoria.normales, b.memoria.normales), (1, 2))

    def test_doble_pulsacion(self):
        sesion = self.partida()
        self.gestor.disparar(sesion.id, 1, 1, 0)  
        with self.assertRaises(AccionCaducada):
            self.gestor.disparar(sesion.id, 1, 1, 0)

    def test_sala_de_espera(self):
        g = self.gestor
        s = g.crear(1, "A")
        with self.assertRaises(FaltanJugadores):
            g.iniciar(s.id, 1)
        g.unir(s.id, 2, "B")
        with self.assertRaises(YaParticipa):
            g.unir(s.id, 2, "B")
        for accion in (lambda: g.agregar_bot(s.id, 2, 100, "Bot"),
                       lambda: g.expulsar(s.id, 2, 1), lambda: g.iniciar(s.id, 2)):
            with self.assertRaises(SoloCreador):
                accion()
        g.agregar_bot(s.id, 1, 100, "Bot")
        g.unir(s.id, 3, "C")
        with self.assertRaises(PartidaLlena):
            g.unir(s.id, 4, "D")
        g.expulsar(s.id, 1, 100)
        self.assertFalse(g.salir(s.id, 3))
        g.iniciar(s.id, 1)
        with self.assertRaises(PartidaEnCurso):
            g.unir(s.id, 4, "D")
        otra = g.crear(5, "E")
        self.assertTrue(g.salir(otra.id, 5))
        with self.assertRaises(PartidaInexistente):
            g.obtener(otra.id)

    def test_expiracion_a_los_diez_minutos(self):
        self.assertEqual(INACTIVIDAD, 600)
        a, b = self.partida(), self.partida()
        self.ahora = 599
        self.gestor.disparar(b.id, 1, 1, 0)
        self.assertEqual(self.gestor.expiradas(), [])
        self.ahora = 600
        self.assertEqual(self.gestor.expiradas(), [a])
        self.assertEqual(len(self.gestor), 1)

    def test_no_expira_mientras_resuelve(self):
        async def comprobar():
            sesion = self.partida()
            self.ahora = 10_000
            async with sesion.lock:
                self.assertEqual(self.gestor.expiradas(), [])
        asyncio.run(comprobar())

    def test_errores_heredan_del_proyecto(self):
        self.assertTrue(issubclass(PartidaInexistente, Errores))


if __name__ == "__main__":
    unittest.main()
