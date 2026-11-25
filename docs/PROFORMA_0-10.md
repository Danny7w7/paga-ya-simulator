# Proforma — Paga-Ya Simulador Educativo (puntos 0–10)
Este resumen cubre los puntos 0–10 de la proforma diligenciada. El presupuesto, la validación y los anexos están en la [versión Word](Proforma_Propuesta_Prototipo_Finanzas_para_Ingenieros.docx).
Proyecto: simulador educativo de microcrédito pagodiario legal. Sin desembolso real.

---

## 0. Identificación del equipo y del proyecto

| Campo | Información |
|---|---|
| Nombre provisional | Paga-Ya Simulador Educativo |
| Integrantes y programa | Danny Zabaleta y Daniel Pacheco, Ingeniería de Sistemas |
| Curso / grupo | Finanzas para Ingenieros, octavo semestre |
| Docente | José Alcalá |
| Fecha de presentación | 16 de septiembre de 2026, según la proforma original |
| Modalidad de prototipo | Software / simulador web |
| Versión de la propuesta | v1.1 |

Repositorio: https://github.com/Danny7w7/paga-ya-simulator — rama `main`.

---

## 1. Título de la propuesta

**Simulador web de microcrédito pagodiario para comparar tasas, cuotas y costo total**

Contiene lo exigido por la guía:
- Producto: simulador web (Django 5.1 + React 18 + Vite).
- Componente financiero. Conversión entre 14 denominaciones, cuota fija, tabla de amortización y comparación con el tope configurado.
- Usuario/contexto: estudiantes de Finanzas para Ingenieros y prestadores/clientes pagodiario en aula y trabajo de campo.

---

## 2. Resumen ejecutivo

El crédito pagodiario forma parte de las opciones de financiación de algunos micronegocios colombianos. Las tasas expresadas en días o semanas dificultan la comparación con ofertas expresadas en tasa efectiva anual (EA). Paga-Ya Simulador Educativo convierte 14 denominaciones de tasa, calcula la cuota con la tasa efectiva del período de pago y genera una tabla de amortización. El comparador convierte a EA el costo de un crédito con un pago final y muestra si la tasa queda por debajo, iguala o supera el tope configurado. El valor de 39,65 % EA se usa como referencia educativa.

La metodología combina diseño del motor financiero, desarrollo modular y validación con casos reproducibles. Las pruebas cubren cuatro frecuencias de pago y tres casos del comparador frente al tope. Además, se midió el tiempo de respuesta en 30 solicitudes locales. El simulador ofrece un entorno para practicar con datos ficticios en `/simulador`.

---

## 3. Planteamiento del problema

**Situación actual y evidencia.** En la EMICRON 2024, el 22,9 % de los micronegocios que solicitaron crédito en 2023 acudió a prestamistas gota a gota. [DANE (2025), p. 32](https://www.dane.gov.co/files/operaciones/EMICRON/bol-EMICRON-2024.pdf).
**Causas.** Desconocimiento de equivalencias (EM vs EA vs Nominal MV) y ausencia de un comparador con el tope de usura.
**Afectados.** Usuarios de crédito pagodiario que necesitan estimar su costo y estudiantes que deben aplicar equivalencias financieras.
**Consecuencias financieras y de aprendizaje.** Con un pago único de $120.000 siete días después de recibir $100.000, el 20 % del período equivale a 1.344.943,72 % EA. El caso permite practicar la comparación en la misma unidad.
**Limitaciones actuales.** El `paga-ya` original utiliza pagos simulados (`models.py:Pago`), una clave fija y `DEBUG=True` (`settings.py`), y un reloj para simular vencimientos (`models.py:RelojSistema`).
**Situación deseada.** Visualizar las equivalencias, la cuota y el costo total, y comparar la EA con un tope de referencia usando datos simulados.

---

## 4. Pregunta de investigación

¿Cómo puede un simulador web presentar tasas equivalentes, cuotas y costos comparables para analizar un microcrédito pagodiario en el aula?

Estructura guía: [simulador web] + [facilitar comprensión/comparación del costo] + [microcrédito pagodiario] + [aula/campo].

---

## 5. Justificación

- **Académica.** Laboratorio para aplicar equivalencias y anualidades a casos de crédito pagodiario.
- **Financiera.** Presenta la EA, el total pagado, los intereses y la relación con el tope de referencia.
- **Tecnológica.** El motor financiero funciona de forma independiente de la interfaz. Django conserva los usuarios y las simulaciones, y React presenta los resultados.
- **Utilidad.** El estudiante puede comparar casos y comprobar qué cambia cuando elige otra frecuencia de pago.
- **Escalabilidad.** El motor se puede reutilizar en otra interfaz y ampliar para cargar referencias históricas por modalidad y vigencia. El presupuesto incluye un VPS de demostración con dominio, HTTPS y copias de seguridad.

---

## 6. Objetivo general

Diseñar un simulador web que convierta tasas, calcule la cuota y la amortización según la frecuencia y compare la tasa equivalente con un tope de referencia, para apoyar la interpretación del costo del crédito pagodiario en el aula.

Verbo + prototipo + finalidad financiera + contexto, según guía.

---

## 7. Objetivos específicos

1. Caracterizar el modelo gota (monto, cuota lineal, mora y reparto FIFO) a partir del código de `paga-ya` para documentar los casos históricos que sirven de comparación.
2. Diseñar el motor de tasas con pivote EA que soporte EM, EA, Nominal MV/MA/TV/TA/SV/SA/AV/AA, Periódica y Diaria/Semanal, con fórmulas documentadas y precisión a 4 decimales. Evidencia: `tasas.py` + tabla de equivalencias.
3. Desarrollar el módulo y la página `/simulador` con amortización según la frecuencia y comparación frente al tope configurado.
4. Verificar la conversión de tasas, la amortización y la comparación con el tope mediante casos reproducibles, y medir el tiempo de respuesta de la API en un entorno local. La evidencia automatizada está en `backend/core/tests_tasas.py`.

---

## 8. Usuarios, beneficiarios y contexto de uso

- **Estudiante.** Practica la conversión de tasas y la interpretación del costo total con casos ficticios en el aula.
- **Usuario de crédito pagodiario.** Consulta qué significa la tasa equivalente y cómo se compara con la referencia desde un celular.
- **Docente o administrador.** Configura el tope de referencia y usa casos de demostración en clase.
- Sin desembolso ni datos sensibles reales; solo simulaciones guardadas por usuario (`mis-simulaciones/`).

---

## 9. Antecedentes y estado de soluciones

Investigación y fundamentos

1. DANE (2025) documenta el uso del crédito informal entre micronegocios. [EMICRON 2024](https://www.dane.gov.co/files/operaciones/EMICRON/bol-EMICRON-2024.pdf).
2. Iregui-Bohórquez et al. (2016) estudian los factores asociados al acceso al crédito formal e informal. [Banco de la República](https://repositorio.banrep.gov.co/bitstream/handle/20.500.12134/6267/be_956.pdf).
3. Tobar-Cruz y Ruiz-Martínez (2025) analizan la relación entre crédito informal, costos y formalización de micronegocios. [Banco de la República](https://doi.org/10.32468/be.1302).
4. García-Bohórquez (2012) evalúa el efecto de la educación financiera sobre conocimientos y habilidades. [Banco de la República](https://doi.org/10.32468/be.687).
5. Dahlquist y Knight (2022) presentan los fundamentos de las anualidades y la amortización. [OpenStax](https://openstax.org/books/principles-finance/pages/8-3-loan-amortization).

Herramientas comparadas

6. El simulador de conversión de tasas de la SFC permite calcular equivalencias. Paga-Ya añade amortización y un caso de crédito pagodiario. [Simulador de la SFC](https://www.superfinanciera.gov.co/publicaciones/61554/consumidor-financieroinformacion-generalsimulador-de-conversion-de-tasas-de-interes-61554/).
7. El simulador de crédito de consumo de Bancolombia estima cuotas y plan de pagos de sus productos. Paga-Ya permite practicar con 14 denominaciones y un tope configurable. [Simulador de Bancolombia](https://www.bancolombia.com/personas/creditos/consumo/simulador-credito-consumo).

Paga-Ya reúne conversiones, amortización y comparación con un tope configurable en un ejercicio reproducible.

---

## 10. Marco conceptual financiero

El motor financiero aplica las siguientes fórmulas, con tasas expresadas en tanto por uno y montos en COP.

- **Tasa efectiva vs nominal (Superfinanciera; BancoRep).** Efectiva capitaliza; nominal solo divide: `i_per = j/m`. En código: `tasas.py:nominal_a_periodica`, `periodica_vencida_a_ea: (1+i)^m-1`. El usuario ingresa `NAMV 24%` y el sistema muestra `EM 2,00% → EA 26,82%` (`convertir_a_ea`, `tabla_tasas_desde_ea`).
- **Vencida vs anticipada.** `iv = ia/(1-ia)`; `EA = (1+iv)^m-1`. Implementado en `periodica_anticipada_a_ea`, `ea_a_periodica_anticipada`. Cubre NAMA/NATA/NASA/NAAA y PMA.
- **Equivalencia por pivote EA.** Cada una de las 14 denominaciones admitidas se convierte a EA. Para la cuota se usa `i = (1 + EA)^(1/m) − 1`, con `m` de 12, 24, 52 o 365 según la frecuencia.
- **Cuota fija Price y amortización.** `R = P*i/(1-(1+i)^-n)`. Con $500.000 a 2 % EM en 12 cuotas, la cuota mensual es $47.280 y la semanal es $42.918 antes del ajuste final.
- **Comparación.** Para un pago final, `EA = (total/capital)^(365/días) − 1`. El comparador informa si queda por debajo, iguala o supera el tope configurado. El valor de referencia de 39,65 % EA es educativo.
- **Costo total.** Se suman las cuotas de la tabla y se obtiene el total de intereses como la diferencia entre el total pagado y el capital.

Las referencias completas están en la sección 28 de la [proforma](Proforma_Propuesta_Prototipo_Finanzas_para_Ingenieros.docx).
