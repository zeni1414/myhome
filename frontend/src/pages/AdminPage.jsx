import { useState } from 'react'
import { Link } from 'react-router-dom'
import { request } from '../data/api.js'
import { REASONS } from '../data/board.js'
import { useLoad } from '../data/useLoad.js'

const TOKEN_KEY = 'myhome-admin-token'

export default function AdminPage() {
  const [token, setToken] = useState(() => sessionStorage.getItem(TOKEN_KEY) || '')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')

  const saveToken = (value) => {
    if (value) sessionStorage.setItem(TOKEN_KEY, value)
    else sessionStorage.removeItem(TOKEN_KEY)
    setToken(value)
  }

  const login = async (e) => {
    e.preventDefault()
    try {
      const data = await request('/api/admin/login', { method: 'POST', json: { password } })
      setPassword('')
      setError('')
      saveToken(data.token)
    } catch (err) {
      setError(err.message)
    }
  }

  if (!token) {
    return (
      <main className="narrow">
        <h1 className="page-title">관리자</h1>
        <form className="panel" onSubmit={login}>
          <label htmlFor="admin-password">관리자 비밀번호</label>
          <input id="admin-password" className="field" type="password" required value={password} onChange={(e) => setPassword(e.target.value)} />
          {error && <span className="error" role="alert">{error}</span>}
          <button className="pill solid end">로그인</button>
        </form>
      </main>
    )
  }
  return <Reports token={token} onLogout={() => saveToken('')} />
}

function Reports({ token, onLogout }) {
  const list = useLoad((signal) => request('/api/admin/reports', { token, signal }), token)
  const [error, setError] = useState('')
  const [confirm, setConfirm] = useState('')

  const act = async (item, action) => {
    try {
      await request(`/api/admin/${item.target_type}s/${item.target_id}`, { method: 'PATCH', token, json: { action } })
      setError('')
      setConfirm('')
      list.reload()
    } catch (err) {
      if (err.status === 401) onLogout()
      else setError(err.message)
    }
  }

  return (
    <main className="narrow">
      <div className="section-head">
        <h1 className="page-title">신고 목록</h1>
        <button className="pill" onClick={onLogout}>로그아웃</button>
      </div>
      {error && <span className="error" role="alert">{error}</span>}
      {list.error && (
        <div className="notice" role="alert">
          <strong>{list.error.message}</strong>
          <button className="pill" onClick={list.error.status === 401 ? onLogout : list.reload}>
            {list.error.status === 401 ? '다시 로그인' : '다시 시도'}
          </button>
        </div>
      )}
      {list.data?.total === 0 && <div className="notice dashed"><strong>처리할 신고가 없습니다</strong></div>}
      {list.data?.items.map((item) => {
        const key = `${item.target_type}-${item.target_id}`
        return (
          <section className="panel" key={key}>
            <strong>
              {item.target_type === 'post' ? '글' : '댓글'} · 신고 {item.count}건 · {item.status === 'hidden' ? '숨김' : '공개'}
            </strong>
            <span className="muted">작성자 {item.nickname}</span>
            <p className="post-body">{item.text}</p>
            <ul>
              {item.reports.map((r, i) => <li key={i}>{REASONS[r.reason]}{r.detail && `: ${r.detail}`}</li>)}
            </ul>
            <div className="inline-form">
              {item.status === 'visible' && <button className="pill" onClick={() => act(item, 'hide')}>숨김</button>}
              <button className="pill" onClick={() => act(item, 'restore')}>{item.status === 'hidden' ? '복구' : '문제 없음'}</button>
              {confirm === key ? (
                <button className="pill solid" onClick={() => act(item, 'delete')}>정말 삭제</button>
              ) : (
                <button className="pill" onClick={() => setConfirm(key)}>삭제</button>
              )}
              {item.status === 'visible' && <Link to={`/board/${item.post_id}`}>글 보기</Link>}
            </div>
          </section>
        )
      })}
    </main>
  )
}
