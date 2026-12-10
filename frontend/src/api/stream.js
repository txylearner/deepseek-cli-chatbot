/** 普通聊天流式读取：逐块解码纯文本，边读边回调。 */

import { ApiError, BASE, readError } from './client'

export async function streamChat({ sessionId, message, signal, onDelta }) {
  const response = await fetch(`${BASE}/chat/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId, message }),
    signal,
  })
  if (!response.ok) throw new ApiError(await readError(response), response.status)
  if (!response.body) throw new ApiError('当前浏览器不支持流式读取响应', 0)

  const reader = response.body.getReader()
  const decoder = new TextDecoder('utf-8')
  let answer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    const chunk = decoder.decode(value, { stream: true })
    answer += chunk
    if (onDelta) onDelta(chunk, answer)
  }
  return answer
}
