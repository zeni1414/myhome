import { useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import PlacePicker from '../components/PlacePicker.jsx'
import { fileUrl, request } from '../data/api.js'
import { CATEGORIES } from '../data/board.js'
import { shrinkImage } from '../data/shrinkImage.js'
import { fetchPlaceDetail } from '../data/tours.js'
import { useLoad } from '../data/useLoad.js'

const MAX_IMAGES = 3
const MAX_BYTES = 5 * 1024 * 1024

// 고칠 글이나 연결할 여행지를 먼저 불러온 뒤에 입력 화면을 보여 준다.
export default function PostFormPage() {
  const { id } = useParams()
  const [params] = useSearchParams()
  const placeId = params.get('place')
  const initial = useLoad(async (signal) => {
    if (id) return { post: await request(`/api/posts/${id}`, { signal }) }
    if (!placeId) return {}
    const place = await fetchPlaceDetail(placeId, signal).catch(() => null)
    return { place }
  }, `${id}:${placeId}`)

  if (!initial.data) {
    return (
      <main className="narrow">
        {initial.error ? (
          <div className="notice" role="alert">
            <strong>{initial.error.message}</strong>
            <Link className="pill" to="/board">게시판으로</Link>
          </div>
        ) : (
          <p role="status">불러오는 중…</p>
        )}
      </main>
    )
  }
  return <PostForm post={initial.data.post} initialPlace={initial.data.place} />
}

function PostForm({ post, initialPlace }) {
  const navigate = useNavigate()
  const [form, setForm] = useState({
    category: post?.category || 'free',
    nickname: post?.nickname || '',
    password: '',
    title: post?.title || '',
    content: post?.content || '',
    website: '',
  })
  const [place, setPlace] = useState(
    post?.place_id ? { id: post.place_id, name: post.place_name } : initialPlace || null,
  )
  const [kept, setKept] = useState(post?.images || [])
  const [files, setFiles] = useState([])
  const [error, setError] = useState('')
  const [sending, setSending] = useState(false)
  const bind = (name) => ({ id: name, value: form[name], onChange: (e) => setForm({ ...form, [name]: e.target.value }) })

  const addFiles = async (e) => {
    const chosen = [...e.target.files]
    e.target.value = ''
    if (kept.length + files.length + chosen.length > MAX_IMAGES) return setError(`사진은 ${MAX_IMAGES}장까지 올릴 수 있습니다.`)
    const picked = await Promise.all(chosen.map(shrinkImage))
    if (picked.some((f) => f.size > MAX_BYTES)) return setError('사진은 한 장에 5MB까지 올릴 수 있습니다.')
    setError('')
    setFiles((current) => [...current, ...picked].slice(0, MAX_IMAGES - kept.length))
  }

  const submit = async (e) => {
    e.preventDefault()
    setSending(true)
    setError('')
    const body = new FormData()
    for (const [name, value] of Object.entries(form)) body.append(name, value)
    body.append('place_id', place?.id || '')
    kept.forEach((image) => body.append('keep_image_ids', image.id))
    files.forEach((file) => body.append('images', file))
    try {
      const saved = await request(post ? `/api/posts/${post.id}` : '/api/posts', { method: post ? 'PATCH' : 'POST', form: body })
      navigate(`/board/${saved.id}`, { replace: true })
    } catch (err) {
      setError(err.message)
      setSending(false)
    }
  }

  return (
    <main className="narrow">
      <h1 className="page-title">{post ? '글 수정' : '글쓰기'}</h1>
      <form className="panel" onSubmit={submit}>
        <label htmlFor="category">말머리</label>
        <select className="field" {...bind('category')}>
          {Object.entries(CATEGORIES).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>

        <label htmlFor="nickname">닉네임</label>
        <input className="field" maxLength={20} placeholder="비우면 익명" {...bind('nickname')} />

        <label htmlFor="password">비밀번호</label>
        <input className="field" type="password" required minLength={4} maxLength={100} autoComplete={post ? 'current-password' : 'new-password'} {...bind('password')} />
        <span className="muted">
          {post ? '글을 쓸 때 정한 비밀번호를 입력하세요.' : '수정·삭제할 때 필요합니다. 잊으면 되찾을 수 없어요.'}
        </span>

        <label htmlFor="title">제목</label>
        <input className="field" required maxLength={100} {...bind('title')} />

        <label htmlFor="content">내용</label>
        <textarea className="field" required maxLength={5000} rows={10} {...bind('content')} />

        <label htmlFor="place-search">여행지 연결(선택)</label>
        <PlacePicker value={place} onChange={setPlace} />

        <label htmlFor="images">사진(최대 {MAX_IMAGES}장, 큰 사진은 자동으로 줄여요)</label>
        <input id="images" type="file" accept="image/jpeg,image/png,image/webp" multiple onChange={addFiles} />
        <ul className="files">
          {kept.map((image) => (
            <li key={image.id}>
              <img src={fileUrl(image.url)} alt="올려 둔 사진" />
              <button type="button" className="link" onClick={() => setKept(kept.filter((x) => x !== image))}>빼기</button>
            </li>
          ))}
          {files.map((file, i) => (
            <li key={`${file.name}-${i}`}>
              <span>{file.name}</span>
              <button type="button" className="link" onClick={() => setFiles(files.filter((x) => x !== file))}>빼기</button>
            </li>
          ))}
        </ul>

        <input className="trap" tabIndex={-1} autoComplete="off" aria-hidden="true" name="website" {...bind('website')} />
        {error && <span className="error" role="alert">{error}</span>}
        <div className="inline-form end">
          <Link className="pill" to={post ? `/board/${post.id}` : '/board'}>취소</Link>
          <button className="pill solid" disabled={sending}>{sending ? '저장 중…' : '저장'}</button>
        </div>
      </form>
    </main>
  )
}
