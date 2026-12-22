// 올리기 전에 사진을 줄여 다시 만든다. 위치 정보가 빠지고, 서버(Workers)가 다시 압축하지 않아도 돼
// 계산 시간 제한에 걸리지 않는다. 그래서 작은 사진도 항상 다시 만든다.
const MAX_SIDE = 1600

export async function shrinkImage(file) {
  let bitmap
  try {
    bitmap = await createImageBitmap(file)
  } catch {
    return file // 읽지 못하는 파일은 그대로 보내 서버가 안내하게 한다.
  }
  const scale = Math.min(1, MAX_SIDE / Math.max(bitmap.width, bitmap.height))
  const canvas = document.createElement('canvas')
  canvas.width = Math.round(bitmap.width * scale)
  canvas.height = Math.round(bitmap.height * scale)
  canvas.getContext('2d').drawImage(bitmap, 0, 0, canvas.width, canvas.height)
  bitmap.close()
  const toBlob = (type) => new Promise((resolve) => canvas.toBlob(resolve, type, 0.85))
  let blob = await toBlob('image/webp')
  // WebP로 저장하지 못하는 브라우저는 PNG를 돌려주므로 JPEG로 바꾼다.
  if (blob?.type !== 'image/webp') blob = await toBlob('image/jpeg')
  if (!blob) return file
  const extension = blob.type === 'image/webp' ? 'webp' : 'jpg'
  return new File([blob], `${file.name.replace(/\.[^.]+$/, '')}.${extension}`, { type: blob.type })
}
