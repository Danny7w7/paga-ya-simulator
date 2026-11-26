import { useEffect, useState } from 'react'
import { api, cop } from '../api'
import './Simulador.css'

const inicial = {
  monto: 100000,
  tasa: 2,
  tipo: 'EM',
  cuotas: 1,
  frecuencia: 'MENSUAL',
  cuotaDiaria: 4000,
  dias: 30,
}

const frecuencias = {
  MENSUAL: 'Mensual',
  QUINCENAL: 'Quincenal',
  SEMANAL: 'Semanal',
  DIARIA: 'Diaria',
}

const formatoTasa = new Intl.NumberFormat('es-CO', { maximumFractionDigits: 4 })
const porcentaje = (valor) => `${formatoTasa.format(valor)} %`

function datosCredito(f) {
  return {
    monto: Number(f.monto),
    tasa_valor_pct: Number(f.tasa),
    tasa_tipo: f.tipo,
    n_cuotas: Number(f.cuotas),
    frecuencia: f.frecuencia,
  }
}

async function calcular(f) {
  const credito = datosCredito(f)
  const total = Number(f.cuotaDiaria) * Number(f.dias)
  const [formal, informal] = await Promise.all([
    api.previsualizar(credito),
    api.gotaComparar(credito.monto, total, Number(f.dias), 'DIARIA'),
  ])
  return { formal, informal, total, dias: Number(f.dias), f }
}

function Indicadores({ datos }) {
  return (
    <dl className="sim-indicadores">
      {datos.map(([nombre, valor]) => (
        <div key={nombre}><dt>{nombre}</dt><dd>{valor}</dd></div>
      ))}
    </dl>
  )
}

function Comparacion({ resultado }) {
  const { formal, informal, total, dias } = resultado
  const diferencia = total - formal.total_pagar
  const frecuencia = frecuencias[formal.frecuencia].toLowerCase()
  const cuotasDiarias = informal.cuota_diaria === informal.ultima_cuota
    ? cop(informal.cuota_diaria)
    : `${cop(informal.cuota_diaria)} · última ${cop(informal.ultima_cuota)}`
  const filas = [
    ['Capital recibido', cop(formal.monto), cop(formal.monto)],
    ['Forma de pago', `${formal.n_cuotas} ${formal.n_cuotas === 1 ? 'cuota' : 'cuotas'} · frecuencia ${frecuencia}`, `${dias} cobros diarios`],
    ['Valor por pago', cop(formal.cuota_valor), cuotasDiarias],
    ['Costo sobre el capital', cop(formal.total_intereses), cop(total - formal.monto)],
    ['Tasa efectiva anual', porcentaje(formal.ea_equiv_pct), porcentaje(informal.gota.ea_pct)],
    ['Total a devolver', cop(formal.total_pagar), cop(total)],
  ]

  return (
    <section className="card sim-panel sim-comparacion" aria-labelledby="comparacion-titulo">
      <h2 id="comparacion-titulo">Lo que cambia al pagar el mismo capital</h2>
      <p className="sim-diferencia">
        {diferencia === 0 ? 'Los totales de estos ejemplos coinciden.'
          : <>Diferencia entre los totales: <strong>{cop(Math.abs(diferencia))}.</strong></>}
      </p>
      <table className="sim-tabla-comparativa">
      <thead><tr><th scope="col">Concepto</th><th scope="col">Crédito formal</th><th scope="col">Cobros diarios</th></tr></thead>
        <tbody>
          {filas.map(([nombre, a, b]) => (
            <tr key={nombre}><th scope="row">{nombre}</th><td>{a}</td><td>{b}</td></tr>
          ))}
        </tbody>
      </table>
      <p className="sim-nota">El total depende del plazo y las condiciones de cada ejemplo. La tasa efectiva anual (EA) muestra ambos costos en una escala equivalente.</p>
    </section>
  )
}

export default function Simulador({ user }) {
  const [tipos, setTipos] = useState([{ codigo: 'EM', nombre: 'Efectiva mensual' }])
  const [f, setF] = useState(inicial)
  const [resultado, setResultado] = useState(null)
  const [conv, setConv] = useState(null)
  const [cargando, setCargando] = useState(true)
  const [convirtiendo, setConvirtiendo] = useState(false)
  const [guardando, setGuardando] = useState(false)
  const [guardado, setGuardado] = useState(null)
  const [error, setError] = useState('')
  const [errorTasa, setErrorTasa] = useState('')
  const [errorGuardado, setErrorGuardado] = useState('')
  const comparacion = resultado?.f === f ? resultado : null
  const formal = comparacion?.formal
  const informal = comparacion?.informal

  useEffect(() => {
    let activa = true
    api.tiposTasa().then(t => { if (activa) setTipos(t) }).catch(() => {})
    calcular(inicial)
      .then(r => { if (activa) setResultado(r) })
      .catch(e => { if (activa) setError(e.message) })
      .finally(() => { if (activa) setCargando(false) })
    return () => { activa = false }
  }, [])

  const cambiar = (campo) => (e) => {
    const valor = e.target.value
    setF(actual => ({ ...actual, [campo]: valor }))
    setError('')
    setErrorGuardado('')
    if (campo === 'tasa' || campo === 'tipo') setErrorTasa('')
  }

  const comparar = async (e) => {
    e.preventDefault()
    setCargando(true)
    setError('')
    try {
      setResultado(await calcular(f))
    } catch (e) {
      setError(e.message)
    } finally {
      setCargando(false)
    }
  }

  const convertir = async () => {
    setConvirtiendo(true)
    setErrorTasa('')
    try {
      setConv(await api.convertir(f.tasa, f.tipo))
    } catch (e) {
      setErrorTasa(e.message)
    } finally {
      setConvirtiendo(false)
    }
  }

  const guardar = async () => {
    setGuardando(true)
    setErrorGuardado('')
    try {
      await api.simular(datosCredito(f))
      setGuardado(f)
    } catch (e) {
      setErrorGuardado(e.message)
    } finally {
      setGuardando(false)
    }
  }

  const equivalencias = conv?.entrada.tipo === f.tipo && conv.entrada.valor_pct === Number(f.tasa) ? conv : null

  return (
    <div className="simulador">
      <header className="sim-intro">
        <h1>Un mismo capital, dos formas de pago</h1>
        <p>Revisa las cuotas y el total que se devuelve en cada ejemplo.</p>
      </header>

      <form onSubmit={comparar}>
        <section className="card sim-panel sim-formal" aria-labelledby="formal-titulo">
          <div className="sim-panel-cabecera">
            <div>
              <h2 id="formal-titulo">Simulación de crédito formal</h2>
              <p>Simula una cuota fija. En cada pago, el interés se calcula sobre el saldo pendiente.</p>
            </div>
            {formal && <div className="sim-tope">
              <span>Referencia EA</span><strong>{porcentaje(formal.usura_ea)}</strong>
              <small>{formal.es_usura ? 'La tasa simulada supera la referencia' : 'La tasa simulada está dentro de la referencia'}</small>
            </div>}
          </div>

          <div className="sim-form-campos">
            <label>Capital para ambos (COP)
              <input type="number" min="10000" max="100000000" step="1" required value={f.monto} onChange={cambiar('monto')} />
            </label>
            <label>Tasa (%)
              <input type="number" min="0" max="1000" step="any" required value={f.tasa} onChange={cambiar('tasa')} />
            </label>
            <label>Tipo de tasa
              <select value={f.tipo} onChange={cambiar('tipo')}>
                {tipos.map(t => <option key={t.codigo} value={t.codigo}>{t.codigo} · {t.nombre}</option>)}
              </select>
            </label>
            <label>Número de cuotas
              <input type="number" min="1" max="60" step="1" required value={f.cuotas} onChange={cambiar('cuotas')} />
            </label>
            <label>Frecuencia
              <select value={f.frecuencia} onChange={cambiar('frecuencia')}>
                {Object.entries(frecuencias).map(([valor, nombre]) => <option key={valor} value={valor}>{nombre}</option>)}
              </select>
            </label>
          </div>

          <div className="sim-acciones">
            <button disabled={cargando}>{cargando ? 'Calculando…' : 'Calcular cuotas'}</button>
            <button type="button" className="sec" disabled={convirtiendo} onClick={convertir}>
              {convirtiendo ? 'Convirtiendo…' : 'Ver equivalencias de tasa'}
            </button>
            {user && formal && (
              <button type="button" className="sec" disabled={guardando || guardado === f} onClick={guardar}>
                {guardado === f ? 'Crédito formal guardado' : guardando ? 'Guardando…' : 'Guardar crédito formal'}
              </button>
            )}
          </div>
          {error && <p className="sim-error" role="alert">{error}</p>}
          {errorTasa && <p className="sim-error" role="alert">{errorTasa}</p>}
          {errorGuardado && <p className="sim-error" role="alert">{errorGuardado}</p>}
          {!cargando && !error && !comparacion && <p className="sim-nota" role="status">Pulsa un botón para calcular con los nuevos datos.</p>}

          {formal && (
            <>
              <Indicadores datos={[
                [`Cuota ${frecuencias[formal.frecuencia].toLowerCase()}`, cop(formal.cuota_valor)],
                ['Intereses', cop(formal.total_intereses)],
                ['Total a devolver', cop(formal.total_pagar)],
                ['Tasa efectiva anual', porcentaje(formal.ea_equiv_pct)],
              ]} />
              <details className="sim-detalle">
                <summary>Ver tabla de amortización</summary>
                <p className="sim-nota">Tasa por cuota {porcentaje(formal.tasa_periodica_pct)}</p>
                <div className="sim-desplazable">
                  <table>
                    <thead><tr><th scope="col">N.º</th><th scope="col">Cuota</th><th scope="col">Interés</th><th scope="col">Capital</th><th scope="col">Saldo</th></tr></thead>
                    <tbody>{formal.tabla.map(r => <tr key={r.numero}><th scope="row">{r.numero}</th><td>{cop(r.cuota)}</td><td>{cop(r.interes)}</td><td>{cop(r.abono_capital)}</td><td>{cop(r.saldo)}</td></tr>)}</tbody>
                  </table>
                </div>
              </details>
            </>
          )}

          {equivalencias && (
            <div className="sim-detalle">
              <h3>Equivalencias de {porcentaje(equivalencias.entrada.valor_pct)} {equivalencias.entrada.tipo}</h3>
              <table>
                <thead><tr><th scope="col">Tipo de tasa</th><th scope="col">Equivalencia</th></tr></thead>
                <tbody>{Object.entries(equivalencias.todas).map(([tipo, valor]) => <tr key={tipo}><th scope="row">{tipo}</th><td>{porcentaje(valor)}</td></tr>)}</tbody>
              </table>
            </div>
          )}
        </section>

        <section className="card sim-panel sim-informal" aria-labelledby="informal-titulo">
          <h2 id="informal-titulo">Cobros diarios en Colombia</h2>
          <p>Ejemplo de préstamo gota a gota: define cuánto recibes, cuánto pagas cada día y por cuántos días. Por ejemplo, $10.000 de capital y $1.000 diarios.</p>
          <div className="sim-form-campos sim-form-diario">
            <label>Cuota diaria (COP)
              <input type="number" min="1" max={Math.floor(Number(f.monto) * 11 / Math.max(1, Number(f.dias) || 1))} step="1" required value={f.cuotaDiaria} onChange={cambiar('cuotaDiaria')} />
            </label>
            <label>Días de cobro
              <input type="number" min="1" max="365" step="1" required value={f.dias} onChange={cambiar('dias')} />
            </label>
            <button className="sec" disabled={cargando}>Actualizar ejemplos</button>
          </div>
          {informal && (
            <>
              <Indicadores datos={[
                ['Capital recibido', cop(formal.monto)],
                ['Recargo acordado', cop(comparacion.total - formal.monto)],
                ['Cuota diaria', cop(informal.cuota_diaria)],
                ['Total a devolver', cop(comparacion.total)],
              ]} />
              <p className="sim-flujo">
                <strong>{comparacion.dias === 1 ? 'Un cobro al día siguiente' : `${comparacion.dias} cobros, uno cada día`}</strong>
                {informal.cuota_diaria !== informal.ultima_cuota && <> · Última cuota ajustada a {cop(informal.ultima_cuota)}</>}
              </p>
              <p className="sim-nota">Tasa equivalente con los cobros diarios <strong>{porcentaje(informal.gota.ea_pct)} EA</strong>{' '}
                · {informal.es_usura ? 'Supera' : 'Está dentro de'} la referencia de {porcentaje(informal.usura_ea)} EA.
              </p>
            </>
          )}
          <a className="sim-fuente" href="https://www.bancadelasoportunidades.gov.co/sites/default/files/2017-01/diagnostico_microseguros.pdf" target="_blank" rel="noreferrer">Fuente sobre el pago diario en Colombia</a>
        </section>
      </form>

      {comparacion && <Comparacion resultado={comparacion} />}
    </div>
  )
}
