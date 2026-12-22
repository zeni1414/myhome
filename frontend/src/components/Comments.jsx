import { useState } from 'react'
import ReportForm from './ReportForm.jsx'
import { request } from '../data/api.js'
import { formatDate } from '../data/board.js'

function Comment({ comment, onChanged }) {
  const [mode, setMode] = useState('') // '' | 'edit' | 'delete' | 'report'
  const [content, setContent] = useState(comment.content)
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')

  const open = (next) => {
    setMode(next)
    setContent(comment.content)
    setPassword('')
    setError('')
  }

  const submit = async (e) => {
    e.preventDefault()
    try {
      if (mode === 'edit') {
        await request(`/api/comments/${comment.id}`, { method: 'PATCH', json: { password, content } })
      } else {
        await request(`/api/comments/${comment.id}/delete`, { method: 'POST', json: { password } })
      }
      open('')
      onChanged()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <li>
      <div className="comment-head">
        <strong>{comment.nickname}</strong>
        <span className="muted">{formatDate(comment.created_at)}</span>
        <span className="comment-actions">
          <button className="link" onClick={() => open('edit')}>수정</button>
          <button className="link" onClick={() => open('delete')}>삭제</button>
          <button className="link" onClick={() => open('report')}>신고</button>
        </span>
      </div>
      {mode !== 'edit' && <p>{comment.content}</p>}
      {(mode === 'edit' || mode === 'delete') && (
        <form className="inline-form" onSubmit={submit}>
          {mode === 'edit' && (
            <textarea className="field full" aria-label="댓글 내용" required maxLength={1000} rows={3} value={content} onChange={(e) => setContent(e.target.value)} />
          )}
          <input className="field" type="password" aria-label="댓글 비밀번호" placeholder="비밀번호" required value={password} onChange={(e) => setPassword(e.target.value)} />
          <button className="pill">{mode === 'edit' ? '저장' : '삭제하기'}</button>
          <button type="button" className="link" onClick={() => open('')}>취소</button>
          {error && <span className="error" role="alert">{error}</span>}
        </form>
      )}
      {mode === 'report' && <ReportForm type="comment" id={comment.id} onClose={() => open('')} />}
    </li>
  )
}

const EMPTY = { nickname: '', password: '', content: '', website: '' }

export default function Comments({ postId, comments, onChanged }) {
  const [form, setForm] = useState(EMPTY)
  const [error, setError] = useState('')
  const [sending, setSending] = useState(false)
  const bind = (name) => ({ value: form[name], onChange: (e) => setForm({ ...form, [name]: e.target.value }) })

  const submit = async (e) => {
    e.preventDefault()
    setSending(true)
    try {
      await request(`/api/posts/${postId}/comments`, { method: 'POST', json: form })
      setForm({ ...form, content: '' })
      setError('')
      onChanged()
    } catch (err) {
      setError(err.message)
    } finally {
      setSending(false)
    }
  }

  return (
    <section className="comments">
      <h3>댓글 {comments.length}</h3>
      <ul>
        {comments.map((c) => <Comment key={c.id} comment={c} onChanged={onChanged} />)}
      </ul>
      <form className="panel" onSubmit={submit}>
        <div className="inline-form">
          <input className="field" aria-label="닉네임" placeholder="닉네임(비우면 익명)" maxLength={20} {...bind('nickname')} />
          <input className="field" type="password" aria-label="비밀번호" placeholder="비밀번호 4자 이상" required minLength={4} maxLength={100} autoComplete="new-password" {...bind('password')} />
        </div>
        <textarea className="field full" aria-label="댓글 내용" placeholder="댓글을 남겨 보세요" required maxLength={1000} rows={3} {...bind('content')} />
        <input className="trap" tabIndex={-1} autoComplete="off" aria-hidden="true" name="website" {...bind('website')} />
        {error && <span className="error" role="alert">{error}</span>}
        <button className="pill solid end" disabled={sending}>댓글 쓰기</button>
      </form>
    </section>
  )
}
