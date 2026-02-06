import { useState, useEffect } from 'react'
import './App.css'

function App() {
  const phrases = [
    "Who are you?",
    "Where does the world come from?",
    "What is the difference between a plant, animal, and human?",
  ]

  const [currentIndex, setCurrentIndex] = useState(0)
  const [showContinue, setShowContinue] = useState(false)

  useEffect(() => {
    if (currentIndex < phrases.length) {
      const timer = setTimeout(() => {
        setCurrentIndex(currentIndex + 1)
      }, 2000)
      return () => clearTimeout(timer)
    } else {
      const timer = setTimeout(() => {
        setShowContinue(true)
      }, 1000)
      return () => clearTimeout(timer)
    }
  }, [currentIndex, phrases.length])

  return (
    <div className="landing-page">
      <div className="phrases-container">
        {phrases.slice(0, currentIndex).map((phrase, index) => (
          <div key={index} className="phrase" style={{ '--delay': `${index * 0.1}s` }}>
            {phrase}
          </div>
        ))}
        {showContinue && <div className="continue-button">Continue</div>}
      </div>
    </div>
  )
}

export default App