import React from 'react';
import { Link } from 'react-router-dom';
import './Home.css';

function Home() {
  return (
    <div className="home-container">
      <div className="hero-section">
        <h1>Welcome to Graph-RAG Diabetes</h1>
        <p>A research prototype for guideline-grounded diabetes information</p>
        
        <div className="cta-buttons">
          <Link to="/chat" className="cta-button primary">
            Chat with AI
          </Link>
          <Link to="/upload" className="cta-button secondary">
            View Graph Formats
          </Link>
        </div>
      </div>
      
      <div className="features-section">
        <h2>Features</h2>
        
        <div className="features-grid">
          <div className="feature-card">
            <div className="feature-icon">💬</div>
            <h3>AI Chat</h3>
            <p>Explore guideline excerpts when a configured graph and model are available.</p>
          </div>
          
          <div className="feature-card">
            <div className="feature-icon">📊</div>
            <h3>Graph Processing</h3>
            <p>Review example JSON and CSV formats; browser upload is not connected.</p>
          </div>
          
          <div className="feature-card">
            <div className="feature-icon">☁️</div>
            <h3>Cloud Storage</h3>
            <p>Cloud ingestion is experimental; no browser upload or validated deployment.</p>
          </div>
          
          <div className="feature-card">
            <div className="feature-icon">🔍</div>
            <h3>Graph Analysis</h3>
            <p>Inspect retrieved graph context; co-mentions are not verified clinical claims.</p>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Home;
