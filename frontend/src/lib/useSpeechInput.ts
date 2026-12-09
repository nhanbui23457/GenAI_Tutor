import { useCallback, useEffect, useRef, useState } from 'react'

// Web Speech API chưa có trong lib.dom của TypeScript; khai báo phần cần dùng.
type RecognitionResult = { isFinal: boolean; 0: { transcript: string } }
type RecognitionEvent = { resultIndex: number; results: ArrayLike<RecognitionResult> }
type Recognition = {
  lang: string
  interimResults: boolean
  continuous: boolean
  onresult: ((event: RecognitionEvent) => void) | null
  onerror: ((event: { error: string }) => void) | null
  onend: (() => void) | null
  start: () => void
  stop: () => void
  abort: () => void
}
type RecognitionCtor = new () => Recognition

function recognitionCtor(): RecognitionCtor | null {
  const w = window as unknown as { SpeechRecognition?: RecognitionCtor; webkitSpeechRecognition?: RecognitionCtor }
  return w.SpeechRecognition ?? w.webkitSpeechRecognition ?? null
}

const ERRORS: Record<string, string> = {
  'not-allowed': 'Em cần cho phép trình duyệt dùng micro nhé.',
  'service-not-allowed': 'Em cần cho phép trình duyệt dùng micro nhé.',
  'no-speech': 'Tí Bot chưa nghe thấy gì, em thử nói lại nhé.',
  'audio-capture': 'Không tìm thấy micro trên máy.',
  network: 'Nhận giọng nói cần kết nối mạng.',
}

/** Nhập bằng giọng nói tiếng Việt (Chrome/Edge). `onText` nhận chữ đã nghe được. */
export function useSpeechInput(onText: (text: string, final: boolean) => void) {
  const supported = typeof window !== 'undefined' && recognitionCtor() !== null
  const [listening, setListening] = useState(false)
  const [error, setError] = useState('')
  const recognition = useRef<Recognition | null>(null)
  const callback = useRef(onText)

  useEffect(() => { callback.current = onText }, [onText])
  useEffect(() => () => recognition.current?.abort(), [])

  const stop = useCallback(() => recognition.current?.stop(), [])

  const start = useCallback(() => {
    const Ctor = recognitionCtor()
    if (!Ctor) return
    recognition.current?.abort()
    const r = new Ctor()
    r.lang = 'vi-VN'
    r.interimResults = true
    r.continuous = false
    r.onresult = (event) => {
      let text = ''
      let final = false
      for (let i = 0; i < event.results.length; i += 1) {
        text += event.results[i][0].transcript
        if (event.results[i].isFinal) final = true
      }
      callback.current(text.trim(), final)
    }
    r.onerror = (event) => { if (event.error !== 'aborted') setError(ERRORS[event.error] ?? 'Không nhận được giọng nói, em thử lại nhé.') }
    r.onend = () => setListening(false)
    recognition.current = r
    setError('')
    setListening(true)
    r.start()
  }, [])

  return { supported, listening, error, start, stop }
}
