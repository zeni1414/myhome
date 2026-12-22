import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import Comments from '../components/Comments.jsx'
import HeartIcon from '../components/HeartIcon.jsx'
import ReportForm from '../components/ReportForm.jsx'
import { clientId, fileUrl, request } from '../data/api.js'
import { CATEGORIES, formatDate } from '../data/board.js'
import { useLoad } from '../data/useLoad.js'

export default function PostPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const post = useLoad((signal) => request(`/api/posts/${id}?client_id=${clientId()}`, { signal }), id)
  const [mode, setMode] = useState('') // '' | 'delete' | 'report'
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const data = post.data

  const toggleLike = async () => {
    try {
      await request(`/api/posts/${id}/like`, { method: 'POST', json: { client_id: clientId() } })
      setError('')
      post.reload()
    } catch (err) {
      setError(err.message)
    }
  }

  const remove = async (e) => {
    e.preventDefault()
    try {
      await request(`/api/posts/${id}/delete`, { method: 'POST', json: { password } })
      navigate('/board', { replace: true })
    } catch (err) {
      setError(err.message)
    }
  }

  if (!data) {
    return (
      <main className="narrow">
        <Link className="pill start" to="/board">← 게시판</Link>
        {post.error ? (
          <div className="notice" role="alert">
            <div>
              <strong>글을 불러오지 못했습니다</strong>
              <span>{post.error.message}</span>
            </div>
            <button className="pill" onClick={post.reload}>다시 시도</button>
          </div>
        ) : (
          <p role="status">불러오는 중…</p>
        )}
      </main>
    )
  }

  return (
    <main className="narrow">
      <Link className="pill start" to="/board">← 게시판</Link>
      <article className="panel post">
        <div>
          <span className="plate static">{CATEGORIES[data.category]}</span>
          <h2>{data.title}</h2>
          <span className="muted">{data.nickname} · {formatDate(data.created_at)}</span>
        </div>
        {data.place_id && <Link to={`/places/${data.place_id}`}>여행지: {data.place_name}</Link>}
        <p className="post-body">{data.content}</p>
        {data.images.map((image, i) => <img key={image.id} src={fileUrl(image.url)} alt={`첨부 사진 ${i + 1}`} />)}
        <button className={`like big self ${data.liked ? 'on' : ''}`} onClick={toggleLike} aria-pressed={data.liked}>
          <HeartIcon size={22} />
          공감 {data.like_count}
        </button>
        <div className="post-actions">
          <Link className="link" to={`/board/${id}/edit`}>수정</Link>
          <button className="link" onClick={() => setMode('delete')}>삭제</button>
          <button className="link" onClick={() => setMode('report')}>신고</button>
        </div>
        {mode === 'delete' && (
          <form className="inline-form" onSubmit={remove}>
            <input className="field" type="password" aria-label="글 비밀번호" placeholder="비밀번호" required value={password} onChange={(e) => setPassword(e.target.value)} />
            <button className="pill">삭제하기</button>
            <button type="button" className="link" onClick={() => { setMode(''); setError('') }}>취소</button>
          </form>
        )}
        {mode === 'report' && <ReportForm type="post" id={data.id} onClose={() => setMode('')} />}
        {error && <span className="error" role="alert">{error}</span>}
      </article>
      <Comments postId={data.id} comments={data.comments} onChanged={post.reload} />
    </main>
  )
}
