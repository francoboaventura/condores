import { useState } from 'react'
import { Modal, useToast } from './ui'
import { ddmm } from './lib/util'
import * as db from './lib/dados'

// Pop-up de boas-vindas: aparece quando o atleta entra e ainda não respondeu
// a rodada aberta (e o churrasco daquela segunda, quando houver).
// A resposta não é definitiva — dá para mudar depois na tela Rodada.
export default function ConfirmaPopup({ rodada, churrasco, jogo, churras, meuAtletaId, onFechar }) {
  const toast = useToast()
  const [vJogo, setVJogo] = useState(jogo || null)
  const [vChurras, setVChurras] = useState(churras || null)
  const [salvando, setSalvando] = useState(false)

  const precisaChurras = !!churrasco
  const pronto = vJogo && (!precisaChurras || vChurras)

  async function salvar() {
    if (!pronto || salvando) return
    setSalvando(true)
    try {
      if (vJogo !== jogo) await db.setConfirmacao(rodada.id, meuAtletaId, vJogo)
      if (precisaChurras && vChurras !== churras) await db.setPresencaEvento(churrasco.id, meuAtletaId, vChurras)
      onFechar(true)
    } catch (e) { toast(e.message); setSalvando(false) }
  }

  const Escolha = ({ valor, aoEscolher, churrasco: ch }) => (
    <div className={`pres grande ${ch ? 'g' : ''}`}>
      <button type="button" className={`sim ${valor === 'S' ? 'on' : ''}`} onClick={() => aoEscolher('S')}>VAI</button>
      <button type="button" className={`nao ${valor === 'N' ? 'on' : ''}`} onClick={() => aoEscolher('N')}>NÃO</button>
    </div>
  )

  return (
    <Modal aberto>
      <div className="conf-pop">
        <h2 style={{ marginBottom: 4 }}>⚽ Segunda {ddmm(rodada.data)}</h2>
        <p className="dica" style={{ marginTop: 0 }}>20h às 21h · Radar</p>

        <div className="conf-linha">
          <div>
            <div className="t">Você vai jogar?</div>
            <div className="sub">A escalação sai na segunda</div>
          </div>
          <Escolha valor={vJogo} aoEscolher={setVJogo} />
        </div>

        {precisaChurras && (
          <div className="conf-linha">
            <div>
              <div className="t">🍖 {churrasco.titulo}</div>
              <div className="sub">No mesmo dia, depois do jogo</div>
            </div>
            <Escolha valor={vChurras} aoEscolher={setVChurras} churrasco />
          </div>
        )}

        <button className="btn" style={{ marginTop: 14 }} disabled={!pronto || salvando} onClick={salvar}>
          {salvando ? 'Salvando…' : pronto ? 'Confirmar' : 'Responda para confirmar'}
        </button>
        <button className="btn sec" style={{ marginTop: 8 }} onClick={() => onFechar(false)}>Responder depois</button>
        <p className="dica" style={{ textAlign: 'center', marginTop: 10 }}>Dá para mudar a resposta depois, na tela Rodada.</p>
      </div>
    </Modal>
  )
}
