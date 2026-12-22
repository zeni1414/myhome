import { useState } from 'react'
import { request } from '../data/api.js'
import { REASONS } from '../data/board.js'

export default function ReportForm({ type, id, onClose }) {
  const [reason, setReason] = useState('ad')
  const [detail, setDetail] = useState('')
  const [message, setMessage] = useState('')
  const [done, setDone] = useState(false)

  const submit = async (e) => {
    e.preventDefault()
    try {
      await request('/api/reports', { method: 'POST', json: { target_type: type, target_id: id, reason, detail } })
      setDone(true)
      setMessage('신고를 접수했습니다.')
    } catch (error) {
      setMessage(error.message)
    }
  }

  return (
    <form className="inline-form" onSubmit={submit}>
      {!done && (
        <>
          <select className="field" aria-label="신고 사유" value={reason} onChange={(e) => setReason(e.target.value)}>
            {Object.entries(REASONS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
          <input className="field grow" aria-label="자세한 내용" placeholder="자세한 내용(선택)" maxLength={200} value={detail} onChange={(e) => setDetail(e.target.value)} />
          <button className="pill">신고하기</button>
        </>
      )}
      <button type="button" className="link" onClick={onClose}>닫기</button>
      {message && <span role="status">{message}</span>}
    </form>
  )
}
