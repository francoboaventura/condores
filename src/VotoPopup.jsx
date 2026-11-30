import { useState } from 'react'
import { Modal, useToast } from './ui'
import { ini } from './lib/util'
import * as db from './lib/dados'

// Pop-up "Atleta Mais Condores": o atleta logado escolhe 3 atletas diferentes.
// Quem já votou em alguém só completa o que falta (o próprio nome e quem já recebeu o voto dele não aparecem).
export default function VotoPopup({ atletas, meuAtletaId, jaFeitos = [], onFechar }) {
  const toast = useToast()
  const faltam = db.VOTOS_POR_ATLETA - jaFeitos.length
  const jaVotados = new Set(jaFeitos.map((v) => v.votado_id))
  const nomeDe = (id) => atletas.find((a) => a.id === id)?.nome || '—'
  const [escolhidos, setEscolhidos] = useState([])   // atletas marcados agora
  const [enviando, setEnviando] = useState(false)
  const [fim, setFim] = useState(null)   // 'ok' | 'ja'

  function marcar(a) {
    if (escolhidos.some((x) => x.id === a.id)) setEscolhidos(escolhidos.filter((x) => x.id !== a.id))
    else if (escolhidos.length < faltam) setEscolhidos([...escolhidos, a])
    else toast(faltam === 1 ? 'Você só tem mais 1 voto' : `Escolha só ${faltam} atletas`)
  }

  async function confirmar() {
    if (escolhidos.length !== faltam || enviando) return
    setEnviando(true)
    try { await db.votar(meuAtletaId, escolhidos.map((a) => a.id), jaFeitos); setFim('ok') }
    catch (e) { if (e.jaVotou) setFim('ja'); else toast(e.message) }
    finally { setEnviando(false) }
  }

  const nomes = (l) => l.length <= 1 ? l.join('') : l.slice(0, -1).join(', ') + ' e ' + l[l.length - 1]
  const todos = [...jaFeitos.map((v) => nomeDe(v.votado_id)), ...escolhidos.map((a) => a.nome)]
  const resta = faltam - escolhidos.length

  return (
    <Modal aberto>
      <div className="voto-pop">
        {fim ? (
          <div className="voto-fim">
            <div className="tr">🏆</div>
            <h2>{fim === 'ok' ? 'Votos registrados!' : 'Esse atleta já votou'}</h2>
            <p>{fim === 'ok' ? `Obrigado! Você votou em ${nomes(todos)}.` : 'Seus votos já tinham sido registrados antes.'}</p>
            <button className="btn" onClick={onFechar}>Ir para o app</button>
          </div>
        ) : (
          <>
            <h2 style={{ marginBottom: 4 }}>🏆 Atleta Mais Condores</h2>
            <p className="dica" style={{ marginTop: 0, marginBottom: 10 }}>
              {jaFeitos.length
                ? <>Agora cada atleta vota em <b>3</b>. Você já votou em <b>{nomes(jaFeitos.map((v) => nomeDe(v.votado_id)))}</b> — escolha mais {faltam}.</>
                : <>Escolha os <b>3</b> atletas em quem você vota.</>}
            </p>
            <div className="lista voto-lista">
              {atletas.filter((a) => a.id !== meuAtletaId && !jaVotados.has(a.id)).map((a) => {
                const on = escolhidos.some((x) => x.id === a.id)
                return (
                  <button key={a.id} className={`item voto-op ${on ? 'on' : ''}`} onClick={() => marcar(a)}>
                    {a.foto_url ? <img className="av foto" src={a.foto_url} alt="" /> : <span className="av camisa">{a.numero ?? ini(a.nome)}</span>}
                    <span className="nome">{a.nome}</span>
                    <span className="marca">{on ? '✓' : ''}</span>
                  </button>
                )
              })}
            </div>
            <button className="btn" style={{ marginTop: 12 }} disabled={resta > 0 || enviando} onClick={confirmar}>
              {enviando ? 'Enviando…' : resta > 0 ? `Escolha mais ${resta}` : 'Confirmar votos'}
            </button>
            <button className="btn sec" style={{ marginTop: 8 }} onClick={onFechar}>Votar depois</button>
          </>
        )}
      </div>
    </Modal>
  )
}
