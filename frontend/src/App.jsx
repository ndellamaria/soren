import { useEffect, useMemo, useState } from 'react'
import './App.css'

const API_BASE = '/api'

const DEFAULT_THEME = 'How people first began to ask philosophical questions'
const ERA_OPTIONS = [
  'Ancient Greece',
  'Hellenistic World',
  'Medieval Europe',
  'Islamic Golden Age',
  'Enlightenment Europe',
]
const SOPHIE_WORLD_QUESTIONS = [
  'Who are you?',
  'Where did the world come from?',
  'What is the difference between a plant, animal and human?',
]

function App() {
  const [theme, setTheme] = useState(DEFAULT_THEME)
  const [era, setEra] = useState(ERA_OPTIONS[0])
  const [age, setAge] = useState(14)
  const [showIntro, setShowIntro] = useState(true)
  const [activeQuestionIndex, setActiveQuestionIndex] = useState(0)
  const [showContinue, setShowContinue] = useState(false)

  const [sessionId, setSessionId] = useState('')
  const [title, setTitle] = useState('')
  const [scene, setScene] = useState('')
  const [sceneImageUrl, setSceneImageUrl] = useState('')
  const [agents, setAgents] = useState([])
  const [transcript, setTranscript] = useState([])
  const [choices, setChoices] = useState([])
  const [done, setDone] = useState(false)
  const [mode, setMode] = useState('ai')
  const [guestPhilosopher, setGuestPhilosopher] = useState('')
  const [quoteEntry, setQuoteEntry] = useState(null)
  const [quoteBook, setQuoteBook] = useState([])

  const [customInput, setCustomInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const hasSession = useMemo(() => Boolean(sessionId), [sessionId])

  useEffect(() => {
    if (!showIntro) return

    const perQuestionMs = 2500
    const timers = SOPHIE_WORLD_QUESTIONS.map((_, index) =>
      setTimeout(() => {
        setActiveQuestionIndex(index)
      }, index * perQuestionMs),
    )

    const continueTimer = setTimeout(() => {
      setShowContinue(true)
    }, SOPHIE_WORLD_QUESTIONS.length * perQuestionMs)

    return () => {
      timers.forEach((timer) => clearTimeout(timer))
      clearTimeout(continueTimer)
    }
  }, [showIntro])

  useEffect(() => {
    const loadQuoteBook = async () => {
      try {
        const response = await fetch(`${API_BASE}/quotes`)
        if (!response.ok) return
        const data = await response.json()
        setQuoteBook(data)
      } catch {
        // non-blocking
      }
    }

    loadQuoteBook()
  }, [])

  const applyState = (data) => {
    setSessionId(data.session_id)
    setTitle(data.title)
    setScene(data.scene)
    setSceneImageUrl(data.scene_image_url || '')
    setAgents(data.agents || [])
    setTranscript(data.transcript || [])
    setChoices(data.choices || [])
    setDone(Boolean(data.done))
    setMode(data.mode || 'ai')
    setGuestPhilosopher(data.guest_philosopher || '')
    setQuoteEntry(data.quote_entry || null)
    setError(data.error || '')
  }

  const startStory = async () => {
    setLoading(true)
    setError('')
    try {
      const response = await fetch(`${API_BASE}/story/start`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          theme,
          era,
          learner_age: Number(age),
        }),
      })

      if (!response.ok) {
        throw new Error(`Start failed (${response.status})`)
      }

      const data = await response.json()
      applyState(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const advanceStory = async ({ choice = '', userInput = '' } = {}) => {
    if (!sessionId || loading || done) return

    setLoading(true)
    setError('')
    try {
      const response = await fetch(`${API_BASE}/story/step`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          session_id: sessionId,
          choice,
          user_input: userInput,
        }),
      })

      if (!response.ok) {
        throw new Error(`Step failed (${response.status})`)
      }

      const data = await response.json()
      applyState(data)
      setCustomInput('')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const reset = () => {
    setSessionId('')
    setTitle('')
    setScene('')
    setSceneImageUrl('')
    setAgents([])
    setTranscript([])
    setChoices([])
    setDone(false)
    setMode('ai')
    setGuestPhilosopher('')
    setQuoteEntry(null)
    setCustomInput('')
    setError('')
  }

  if (showIntro) {
    return (
      <main className="intro-shell">
        <section className="intro-stage">
          <p key={activeQuestionIndex} className="intro-question">
            {SOPHIE_WORLD_QUESTIONS[activeQuestionIndex]}
          </p>
          {showContinue && (
            <button className="intro-continue" onClick={() => setShowIntro(false)}>
              Continue
            </button>
          )}
        </section>
      </main>
    )
  }

  return (
    <main className="app-shell">
      <section className="hero">
        <h1>Soren Story Studio</h1>
        <p>
          Interactive AI storytelling for the history of philosophy. Sophie and Alberto respond to
          your choices, guest philosophers interject, and each scene is illustrated.
        </p>
      </section>

      {!hasSession && (
        <section className="panel">
          <h2>Start A Story</h2>

          <label>
            Theme
            <input
              value={theme}
              onChange={(e) => setTheme(e.target.value)}
              placeholder="What philosophical question should anchor the story?"
            />
          </label>

          <label>
            Era
            <select value={era} onChange={(e) => setEra(e.target.value)}>
              {ERA_OPTIONS.map((option) => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </select>
          </label>

          <label>
            Learner Age
            <input
              type="number"
              min={10}
              max={18}
              value={age}
              onChange={(e) => setAge(e.target.value)}
            />
          </label>

          <button disabled={loading} onClick={startStory}>
            {loading ? 'Starting...' : 'Begin'}
          </button>
        </section>
      )}

      {hasSession && (
        <section className="panel">
          <header className="story-header">
            <div>
              <h2>{title}</h2>
              <p>Agents: {agents.join(', ')}</p>
              <p className="mode">Engine mode: {mode === 'ai' ? 'AI agents' : 'Fallback'}</p>
              {guestPhilosopher && <p className="guest">Guest philosopher: {guestPhilosopher}</p>}
            </div>
            <button className="secondary" onClick={reset}>
              New Story
            </button>
          </header>

          <div className="media-grid">
            <article className="scene">
              <h3>Scene</h3>
              <p>{scene}</p>
            </article>

            <article className="image-card">
              <h3>Scene Illustration</h3>
              {sceneImageUrl ? (
                <img src={sceneImageUrl} alt="Story scene illustration" />
              ) : (
                <p>No scene image yet.</p>
              )}
            </article>
          </div>

          {quoteEntry && (
            <article className="quote-feature">
              <h3>Featured Quote</h3>
              <blockquote>"{quoteEntry.quote}"</blockquote>
              <p>- {quoteEntry.philosopher}</p>
            </article>
          )}

          <article className="transcript">
            <h3>Dialogue</h3>
            {transcript.map((turn, idx) => (
              <div
                key={idx}
                className={`turn ${turn.kind === 'narration' ? 'narration' : ''} ${turn.kind === 'interjection' ? 'interjection' : ''}`}
              >
                <strong>{turn.speaker}</strong>
                <span>{turn.message}</span>
              </div>
            ))}
          </article>

          {!done && (
            <section className="controls">
              <h3>Choose The Next Direction</h3>
              <div className="choices">
                {choices.map((choice) => (
                  <button
                    key={choice}
                    className="choice"
                    disabled={loading}
                    onClick={() => advanceStory({ choice })}
                  >
                    {choice}
                  </button>
                ))}
              </div>

              <div className="custom">
                <input
                  value={customInput}
                  onChange={(e) => setCustomInput(e.target.value)}
                  placeholder="Or ask your own question..."
                />
                <button
                  disabled={loading || !customInput.trim()}
                  onClick={() => advanceStory({ userInput: customInput.trim() })}
                >
                  Ask
                </button>
              </div>
            </section>
          )}

          {done && (
            <p className="done">This chapter is complete. Start a new story to explore another path.</p>
          )}

          <article className="quote-book">
            <h3>Quote Book</h3>
            {quoteBook.length === 0 && <p>Quote book unavailable.</p>}
            {quoteBook.map((entry, idx) => (
              <div key={`${entry.philosopher}-${idx}`} className="quote-row">
                <strong>{entry.philosopher}</strong>
                <span>"{entry.quote}"</span>
              </div>
            ))}
          </article>
        </section>
      )}

      {error && <div className="error">Error: {error}</div>}
    </main>
  )
}

export default App
