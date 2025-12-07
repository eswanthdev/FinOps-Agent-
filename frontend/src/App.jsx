import React, { useState, useEffect } from 'react'
import './App.css'

function App() {
  const [recommendations, setRecommendations] = useState([])
  const [loading, setLoading] = useState(true)
  const [actionStatus, setActionStatus] = useState(null)

  useEffect(() => {
    fetchRecommendations()
  }, [])

  const fetchRecommendations = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/recommendations')
      const data = await response.json()
      setRecommendations(data)
      setLoading(false)
    } catch (error) {
      console.error('Error fetching recommendations:', error)
      setLoading(false)
    }
  }

  const handleApprove = async (rec) => {
    setActionStatus(`Remediating ${rec.id}...`)
    try {
      const response = await fetch('http://localhost:8000/api/remediate', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          resource_id: rec.id,
          resource_type: rec.type,
          region: rec.region
        }),
      })
      const result = await response.json()
      if (response.ok) {
        setActionStatus(`Success: ${result.message}`)
        // Refresh list
        fetchRecommendations()
      } else {
        setActionStatus(`Error: ${result.detail}`)
      }
    } catch (error) {
      setActionStatus(`Error: ${error.message}`)
    }
  }

  return (
    <div className="container">
      <h1>AWS FinOps Agent</h1>
      <div className="status-bar">
        {loading ? "Loading recommendations..." : `${recommendations.length} recommendations found`}
      </div>

      {actionStatus && <div className="action-status">{actionStatus}</div>}

      <div className="card-grid">
        {recommendations.map((rec) => (
          <div key={rec.id} className={`card ${rec.type}`}>
            <div className="card-header">
              <span className="type-badge">{rec.type.toUpperCase()}</span>
              <span className="region">{rec.region}</span>
            </div>
            <h3>{rec.id}</h3>
            <p className="description">{rec.description}</p>
            <div className="savings">Potential Savings: {rec.savings}</div>
            <button onClick={() => handleApprove(rec)} className="approve-btn">
              Approve Fix
            </button>
          </div>
        ))}
      </div>
    </div>
  )
}

export default App
