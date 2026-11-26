"""
Motor financiero Paga-Ya Simulador Educativo.

Escalable: toda conversión pasa por E.A. como pivote canónico.
Soporta absolutamente todas las tasas del mercado colombiano:
EM, EA, Nominal Anual MV/MA/TV/TA/SV/SA/AV/AA, Periódica MV/MA,
Efectiva Diaria/Semanal (para comparar el gota).

Sin dependencias externas. Puro + testeable.
"""
from math import exp, expm1, isclose, isfinite, log1p

# m = periodos por año para cada nominal
M_POR_NOMINAL = {
    'NAMV': 12, 'NAMA': 12,
    'NATV': 4, 'NATA': 4,
    'NASV': 2, 'NASA': 2,
    'NAAV': 1, 'NAAA': 1,
}

PERIODOS_POR_ANIO = {
    'MENSUAL': 12,
    'QUINCENAL': 24,
    'SEMANAL': 52,
    'DIARIA': 365,
}

TIPOS_TASA = [
    ('EM', 'Efectivo Mensual'),
    ('EA', 'Efectivo Anual'),
    ('NAMV', 'Nominal Anual Mes Vencido'),
    ('NAMA', 'Nominal Anual Mes Anticipado'),
    ('NATV', 'Nominal Anual Trimestre Vencido'),
    ('NATA', 'Nominal Anual Trimestre Anticipado'),
    ('NASV', 'Nominal Anual Semestre Vencido'),
    ('NASA', 'Nominal Anual Semestre Anticipado'),
    ('NAAV', 'Nominal Anual Año Vencido (=EA nominal)'),
    ('NAAA', 'Nominal Anual Año Anticipado'),
    ('PMV', 'Periódica Mensual Vencida (=EM)'),
    ('PMA', 'Periódica Mensual Anticipada'),
    ('ED', 'Efectiva Diaria'),
    ('ES', 'Efectiva Semanal'),
]

TIPOS_VALIDOS = {c for c, _ in TIPOS_TASA}


def _pct_a_tanto(valor_pct: float) -> float:
    return float(valor_pct) / 100.0


def _tanto_a_pct(tanto: float) -> float:
    return float(tanto) * 100.0


def nominal_a_periodica(j_nominal_pct: float, m: int, anticipada: bool = False) -> float:
    """Nominal anual (en %) -> tasa periódica (tanto). Si anticipada, es ia."""
    if m <= 0:
        raise ValueError("m debe ser >= 1")
    j = _pct_a_tanto(j_nominal_pct)
    return j / m


def periodica_vencida_a_ea(i_per: float, m: float) -> float:
    return expm1(m * log1p(i_per))


def periodica_anticipada_a_ea(ia: float, m: int) -> float:
    if ia >= 1:
        raise ValueError("Tasa anticipada inválida (>=100%)")
    iv = ia / (1 - ia)  # vencida equivalente del periodo
    return periodica_vencida_a_ea(iv, m)


def ea_a_periodica_vencida(ea_tanto: float, m: int) -> float:
    return expm1(log1p(ea_tanto) / m)


def ea_a_periodica_anticipada(ea_tanto: float, m: int) -> float:
    iv = ea_a_periodica_vencida(ea_tanto, m)
    return iv / (1 + iv)


def convertir_a_ea(valor_pct: float, tipo: str, *, decimales: int | None = 4) -> float:
    """Convierte a EA en porcentaje. Con decimales=None conserva la precisión de cálculo."""
    t = (tipo or '').upper().strip()
    if t not in TIPOS_VALIDOS:
        raise ValueError(f"Tipo de tasa inválido: {tipo}. Válidos: {sorted(TIPOS_VALIDOS)}")
    if not 0 <= valor_pct <= 1000:
        raise ValueError("Tasa fuera de rango razonable (0-1000%)")

    v = float(valor_pct)
    if t == 'EA' or t == 'NAAV':
        return v if decimales is None else round(v, decimales)

    try:
        if t in ('EM', 'PMV'):
            ea = periodica_vencida_a_ea(_pct_a_tanto(v), PERIODOS_POR_ANIO['MENSUAL'])
        elif t == 'PMA':
            ea = periodica_anticipada_a_ea(_pct_a_tanto(v), PERIODOS_POR_ANIO['MENSUAL'])
        elif t == 'ED':
            ea = periodica_vencida_a_ea(_pct_a_tanto(v), PERIODOS_POR_ANIO['DIARIA'])
        elif t == 'ES':
            ea = periodica_vencida_a_ea(_pct_a_tanto(v), PERIODOS_POR_ANIO['SEMANAL'])
        else:
            m = M_POR_NOMINAL[t]
            i_per = nominal_a_periodica(v, m)
            if t.endswith('A'):
                ea = periodica_anticipada_a_ea(i_per, m)
            else:
                ea = periodica_vencida_a_ea(i_per, m)
    except OverflowError as error:
        raise ValueError("La tasa efectiva anual excede el rango del simulador") from error

    ea_pct = _tanto_a_pct(ea)
    if not isfinite(ea_pct):
        raise ValueError("La tasa efectiva anual excede el rango del simulador")
    return ea_pct if decimales is None else round(ea_pct, decimales)


def convertir_desde_ea(ea_pct: float, tipo_destino: str) -> float:
    """E.A. (en %) -> cualquier tasa (en %)."""
    t = (tipo_destino or '').upper().strip()
    if t not in TIPOS_VALIDOS:
        raise ValueError(f"Tipo destino inválido: {tipo_destino}")
    ea = _pct_a_tanto(float(ea_pct))
    if ea < 0:
        raise ValueError("EA no puede ser negativa")
    if t == 'EA' or t == 'NAAV':
        return round(float(ea_pct), 4)
    if t == 'EM' or t == 'PMV':
        return round(_tanto_a_pct(ea_a_periodica_vencida(ea, 12)), 4)
    if t == 'PMA':
        return round(_tanto_a_pct(ea_a_periodica_anticipada(ea, 12)), 4)
    if t == 'ED':
        return round(_tanto_a_pct(ea_a_periodica_vencida(ea, 365)), 4)
    if t == 'ES':
        return round(_tanto_a_pct(ea_a_periodica_vencida(ea, 52)), 4)
    if t in M_POR_NOMINAL:
        m = M_POR_NOMINAL[t]
        if t == 'NAAA':
            ia = ea_a_periodica_anticipada(ea, 1)
            return round(_tanto_a_pct(ia * 1), 4)
        anticipada = t.endswith('A') and t != 'NAAV'
        if anticipada:
            ia = ea_a_periodica_anticipada(ea, m)
            return round(_tanto_a_pct(ia * m), 4)
        iv = ea_a_periodica_vencida(ea, m)
        return round(_tanto_a_pct(iv * m), 4)
    raise ValueError(f"Conversión no implementada para {t}")


def tabla_tasas_desde_ea(ea_pct: float) -> dict:
    """Devuelve todas las equivalencias desde una EA. Clave para 'absolutamente todas'."""
    return {codigo: convertir_desde_ea(ea_pct, codigo) for codigo, _ in TIPOS_TASA}


def em_desde_ea(ea_pct: float) -> float:
    return convertir_desde_ea(ea_pct, 'EM')


def ea_desde_em(em_pct: float) -> float:
    return convertir_a_ea(em_pct, 'EM')


def comparar_con_tope(ea_pct: float, tope_ea_pct: float) -> int:
    """Retorna -1, 0 o 1 según la tasa esté debajo, iguale o supere el tope EA."""
    if isclose(ea_pct, tope_ea_pct, rel_tol=1e-12):
        return 0
    return 1 if ea_pct > tope_ea_pct else -1


def cuota_fija(monto: int, tasa_periodica_pct: float, n: int) -> int:
    """Cuota fija Price con la tasa efectiva por cuota. Retorna COP redondeado."""
    if monto <= 0 or n < 1:
        raise ValueError("Monto y n inválidos")
    i = _pct_a_tanto(tasa_periodica_pct)
    if i < 0:
        raise ValueError("Tasa negativa")
    if i == 0:
        return round(monto / n)
    r = monto * i / -expm1(-n * log1p(i))
    return round(r)


def generar_tabla_amortizacion(monto: int, tasa_periodica_pct: float, n: int) -> dict:
    """Tabla cuota fija. Retorna cuotas + totales. Todo en COP."""
    i = _pct_a_tanto(tasa_periodica_pct)
    cuota = cuota_fija(monto, tasa_periodica_pct, n)
    saldo = float(monto)
    filas = []
    total_intereses = 0
    for k in range(1, n + 1):
        interes = round(saldo * i) if i > 0 else 0
        if k == n:
            # última cuota ajusta redondeo
            abono = round(saldo)
            cuota_k = abono + interes
            saldo = 0
        else:
            abono = cuota - interes
            cuota_k = cuota
            saldo = round(saldo - abono)
        total_intereses += interes
        filas.append({
            'numero': k,
            'cuota': cuota_k,
            'interes': interes,
            'abono_capital': abono,
            'saldo': max(0, saldo),
        })
    return {
        'cuota_fija': cuota,
        'total_pagar': sum(f['cuota'] for f in filas),
        'total_intereses': total_intereses,
        'filas': filas,
    }


def tasa_gota_implicita(
    monto_prestado: int, monto_total_gota: int, dias_plazo: int, *, decimales_ea: int | None = 2,
) -> dict:
    """Convierte un 'gota' (100mil->120mil/7d) a tasas formales para comparar contra usura."""
    if monto_prestado <= 0 or monto_total_gota < monto_prestado or dias_plazo < 1:
        raise ValueError("Parámetros gota inválidos")
    try:
        i_periodo = (monto_total_gota - monto_prestado) / monto_prestado
        ed_pct = _tanto_a_pct(ea_a_periodica_vencida(i_periodo, dias_plazo))
        ea_pct = _tanto_a_pct(periodica_vencida_a_ea(i_periodo, 365 / dias_plazo))
    except OverflowError as error:
        raise ValueError("La tasa efectiva anual excede el rango del simulador") from error
    if not isfinite(ea_pct):
        raise ValueError("La tasa efectiva anual excede el rango del simulador")
    return {
        'i_plazo_pct': round(i_periodo * 100, 2),
        'ed_pct': round(ed_pct, 4),
        'em_pct': convertir_desde_ea(ea_pct, 'EM') if ea_pct < 1e9 else None,
        'ea_pct': ea_pct if decimales_ea is None else round(ea_pct, decimales_ea),
    }


def tasa_gota_cuotas_diarias(monto_prestado: int, monto_total: int, dias: int) -> tuple[dict, int, int]:
    """TIR diaria de pagos consecutivos, con ajuste en la última cuota."""
    if not 1 <= dias <= 365:
        raise ValueError('El plazo diario debe estar entre 1 y 365 días')
    if not 10_000 <= monto_prestado <= 100_000_000:
        raise ValueError('El capital debe estar entre $10.000 y $100.000.000')
    if not monto_prestado <= monto_total <= monto_prestado * 11:
        raise ValueError('El total debe cubrir el capital y el recargo puede ser de hasta 1.000 %')

    cuota, ajuste = divmod(monto_total, dias)
    ultima_cuota = cuota + ajuste
    recargo = (monto_total - monto_prestado) / monto_prestado
    log_diario = 0.0
    if recargo > 0:
        # Un pago único el primer día da la cota superior. El valor
        # presente de los pagos diarios decrece al aumentar la tasa.
        inferior, superior = 0.0, log1p(recargo)
        for _ in range(64):
            log_diario = (inferior + superior) / 2
            valor_presente = (
                cuota * (-expm1(-(dias - 1) * log_diario)) / expm1(log_diario)
                + ultima_cuota * exp(-dias * log_diario)
            )
            if valor_presente > monto_prestado:
                inferior = log_diario
            else:
                superior = log_diario

    try:
        ea_pct = _tanto_a_pct(expm1(PERIODOS_POR_ANIO['DIARIA'] * log_diario))
    except OverflowError as error:
        raise ValueError('La tasa efectiva anual excede el rango del simulador') from error
    if not isfinite(ea_pct):
        raise ValueError('La tasa efectiva anual excede el rango del simulador')
    return {
        'i_plazo_pct': round(_tanto_a_pct(recargo), 2),
        'ed_pct': round(_tanto_a_pct(expm1(log_diario)), 4),
        'em_pct': convertir_desde_ea(ea_pct, 'EM') if ea_pct < 1e9 else None,
        'ea_pct': ea_pct,
    }, cuota, ultima_cuota
