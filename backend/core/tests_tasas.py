"""Tests motor tasas. Corre con: python manage.py test core.tests_tasas"""
import json
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import RequestFactory, SimpleTestCase
from django.utils import timezone

from core import tasas as T, views
from core.models import Simulacion


class TasasTest(SimpleTestCase):
    def test_em_ea_ida_vuelta(self):
        ea = T.convertir_a_ea(2.0, 'EM')
        # 2% EM ≈ 26.82% EA
        self.assertAlmostEqual(ea, 26.82, delta=0.05)
        em = T.convertir_desde_ea(ea, 'EM')
        self.assertAlmostEqual(em, 2.0, delta=0.01)

    def test_todas_desde_ea(self):
        tabla = T.tabla_tasas_desde_ea(26.824179)
        for k in ['EM', 'EA', 'NAMV', 'NAMA', 'NATV', 'NATA', 'NASV', 'NASA', 'PMV', 'PMA', 'ED', 'ES']:
            self.assertIn(k, tabla)
        self.assertAlmostEqual(tabla['EM'], 2.0, delta=0.02)

    def test_nominal_mv(self):
        # 24% NAMV -> periódica 2% -> EA 26.82%
        ea = T.convertir_a_ea(24.0, 'NAMV')
        self.assertAlmostEqual(ea, 26.82, delta=0.05)

    def test_cuota_fija(self):
        c = T.cuota_fija(1_000_000, 2.0, 12)
        self.assertTrue(90000 < c < 110000)
        tabla = T.generar_tabla_amortizacion(1_000_000, 2.0, 12)
        self.assertEqual(len(tabla['filas']), 12)
        self.assertEqual(tabla['filas'][-1]['saldo'], 0)

    def test_gota_es_usura(self):
        g = T.tasa_gota_implicita(100000, 120000, 7)
        self.assertGreater(g['ea_pct'], 39.65)

    def test_gota_diario_descuenta_cada_pago_y_ajusta_ultima_cuota(self):
        monto, total, dias = 100_000, 120_013, 30
        tasas, cuota, ultima_cuota = T.tasa_gota_cuotas_diarias(monto, total, dias)
        self.assertEqual((cuota, ultima_cuota), (4_000, 4_013))
        self.assertEqual((dias - 1) * cuota + ultima_cuota, total)
        tasa_diaria = (1 + tasas['ea_pct'] / 100) ** (1 / 365) - 1
        pagos = [cuota] * (dias - 1) + [ultima_cuota]
        valor_presente = sum(pago / (1 + tasa_diaria) ** dia for dia, pago in enumerate(pagos, 1))
        self.assertAlmostEqual(valor_presente, monto, places=6)
        self.assertGreater(tasas['ea_pct'], T.tasa_gota_implicita(monto, total, dias)['ea_pct'])


class SimulacionTasasTest(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()

    @patch('core.views._usura_vigente_ea', return_value=39.65)
    def test_comparador_distingue_tasas_debajo_iguales_y_superiores_al_tope(self, _tope):
        casos = [
            (1_000_000, False, 'Queda por debajo del tope configurado.'),
            (1_396_499, False, 'Queda por debajo del tope configurado.'),
            (1_396_500, False, 'Iguala el tope configurado.'),
            (1_396_501, True, 'Supera el tope configurado.'),
        ]
        for total, es_usura, estado in casos:
            with self.subTest(total=total):
                request = self.factory.get('/api/tasas/gota-comparar/', {
                    'monto_prestado': 1_000_000,
                    'monto_total': total,
                    'dias': 365,
                })
                response = views.api_gota_comparar(request)
                self.assertEqual(response.status_code, 200)
                resultado = json.loads(response.content)['data']
                self.assertEqual(resultado['es_usura'], es_usura)
                self.assertIn(estado, resultado['mensaje'])

    @patch('core.views._usura_vigente_ea', return_value=39.65)
    def test_comparador_diario_determina_cuotas_y_tope(self, _tope):
        casos = [(100_000, 30, False), (120_000, 30, True)]
        for total, dias, supera in casos:
            with self.subTest(total=total):
                response = self.client.get('/api/tasas/gota-comparar/', {
                    'modalidad': 'DIARIA', 'monto_prestado': 100_000, 'monto_total': total, 'dias': dias,
                })
                self.assertEqual(response.status_code, 200)
                resultado = response.json()['data']
                self.assertEqual(resultado['es_usura'], supera)
                self.assertEqual(resultado['cuota_diaria'] * (dias - 1) + resultado['ultima_cuota'], total)
                if total == 100_000:
                    self.assertEqual(resultado['gota']['ea_pct'], 0)

        response = self.client.get('/api/tasas/gota-comparar/', {'modalidad': 'DIARIA', 'dias': 366})
        self.assertEqual(response.status_code, 400)

    @patch('core.views._usura_vigente_ea', return_value=39.65)
    def test_previsualizar_es_publico_y_calcula_sin_guardar(self, _tope):
        response = self.client.post('/api/simular/previsualizar/', {
            'monto': 100_000, 'tasa_valor_pct': 2, 'tasa_tipo': 'EM', 'n_cuotas': 1,
        }, content_type='application/json')
        self.assertEqual(response.status_code, 200)
        resultado = response.json()['data']
        self.assertNotIn('id', resultado)
        self.assertNotIn('created_at', resultado)
        self.assertEqual(resultado['total_pagar'], 102_000)
        self.assertEqual(resultado['total_intereses'], 2_000)
        self.assertEqual(resultado['frecuencia'], 'MENSUAL')
        self.assertEqual(resultado['tasa_periodica_pct'], 2)
        self.assertEqual(resultado['tabla'][-1]['saldo'], 0)

    @patch('core.views._usura_vigente_ea', return_value=39.65)
    def test_simular_calcula_cuota_y_amortizacion_por_frecuencia(self, _tope):
        casos = {
            'MENSUAL': (2.0, 47_280, 567_358),
            'QUINCENAL': (0.9950, 44_410, 532_928),
            'SEMANAL': (0.4580, 42_918, 515_009),
            'DIARIA': (0.0651, 41_843, 502_119),
        }
        for frecuencia, (tasa, cuota, total) in casos.items():
            with self.subTest(frecuencia=frecuencia):
                request = self.factory.post('/api/simular/', {
                    'monto': 500_000,
                    'tasa_valor_pct': 2,
                    'tasa_tipo': 'EM',
                    'n_cuotas': 12,
                    'frecuencia': frecuencia,
                }, content_type='application/json')
                request.user = User(username='simulacion-prueba')

                with patch.object(Simulacion.objects, 'create', side_effect=self.crear_simulacion_temporal):
                    response = views.api_simular(request)

                self.assertEqual(response.status_code, 200)
                resultado = json.loads(response.content)['data']
                self.assertEqual(resultado['frecuencia'], frecuencia)
                self.assertEqual(resultado['tasa_periodica_pct'], tasa)
                self.assertEqual(resultado['cuota_valor'], cuota)
                self.assertEqual(resultado['total_pagar'], total)
                self.assertEqual(sum(fila['abono_capital'] for fila in resultado['tabla']), 500_000)
                self.assertEqual(resultado['tabla'][-1]['saldo'], 0)

    @staticmethod
    def crear_simulacion_temporal(**campos):
        return Simulacion(pk=1, created_at=timezone.now(), **campos)
