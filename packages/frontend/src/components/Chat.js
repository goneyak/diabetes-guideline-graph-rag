import React, { useState, useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import './Chat.css';
import GraphDisplay from './GraphDisplay';
import {loadChatEndpoint, requestChat} from '../apiContract';

function Chat() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [apiEndpoint, setApiEndpoint] = useState(null);
  const messagesEndRef = useRef(null);
  const activeRequest = useRef(null);
  const [configLoading, setConfigLoading] = useState(true);

  useEffect(() => {
    const controller = new AbortController();
    let active = true;
    loadChatEndpoint(fetch, window.location.href, process.env.REACT_APP_API_ENDPOINT, controller.signal)
      .then(endpoint => {
        if (active) {
          setApiEndpoint(endpoint);
          setConfigLoading(false);
        }
      });
    return () => {
      active = false;
      controller.abort();
      activeRequest.current?.abort();
    };
  }, []);

  // Scroll to bottom whenever messages change
  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const handleInputChange = (e) => {
    setInput(e.target.value);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!input.trim() || !apiEndpoint || activeRequest.current || input.length > 16000) return;
    const controller = new AbortController();
    activeRequest.current = controller;
    const timeout = setTimeout(() => controller.abort(), 35000);
    const userMessage = {text: input, sender: 'user', timestamp: new Date()};
    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);
    try {
      const data = await requestChat(fetch, apiEndpoint, userMessage.text, controller.signal);
      setMessages(prev => [...prev, {
        text: data.message, sender: 'ai', timestamp: new Date(),
        graphData: data.graphData, malformedGraph: data.malformedGraph
      }]);
    } catch (error) {
      // Only authored API errors are surfaced; network/JSON errors may contain
      // implementation details. Avoid logging question or graph contents.
      const known = ['The question was rejected as invalid.', 'The question is too long.',
        'The model service failed. No evidence-based answer was produced.',
        'The graph or model service is unavailable. This is not a finding of insufficient clinical evidence.',
        'The request failed. No answer was produced.',
        'Invalid chat response: no answer was produced.'];
      const message = controller.signal.aborted ? 'The request timed out or was cancelled.' :
        known.includes(error?.message) ? error.message : 'The request failed. No answer was produced.';
      setMessages(prev => [...prev, {text: message, sender: 'ai', timestamp: new Date(), isError: true}]);
    } finally {
      clearTimeout(timeout);
      if (activeRequest.current === controller) {
        activeRequest.current = null;
        setIsLoading(false);
      }
    }
  };

  // Format timestamp
  const formatTime = (timestamp) => {
    return new Intl.DateTimeFormat('en-US', {
      hour: '2-digit',
      minute: '2-digit'
    }).format(timestamp);
  };

  return (
    <div className="chat-container">
      <div className="chat-header">
        <h2>Chat with Graph-RAG Diabetes</h2>
        <p>Research prototype. Do not enter identifiable patient information.</p>
        {configLoading ? <p role="status">Loading API configuration…</p> :
          !apiEndpoint && <p role="alert">Chat API is not configured. Questions will not be sent.</p>}
      </div>
      
      <div className="messages-container">
        {messages.length === 0 ? (
          <div className="empty-chat">
            <p>Send a message to start chatting with Graph-RAG Diabetes</p>
          </div>
        ) : (
          messages.map((message, index) => (
            <div 
              key={index} 
              className={`message ${message.sender} ${message.isError ? 'error' : ''}`}
            >
              <div className="message-content">
                {message.sender === 'ai' ? (
                  <ReactMarkdown skipHtml disallowedElements={['img']}>{message.text}</ReactMarkdown>
                ) : (
                  <p>{message.text}</p>
                )}
                <span className="timestamp">{formatTime(message.timestamp)}</span>
                {message.malformedGraph && <p role="alert">Graph response was invalid; visualization omitted.</p>}
                {message.graphData && <GraphDisplay graphData={message.graphData} apiEndpoint={apiEndpoint} />}
              </div>
            </div>
          ))
        )}
        
        {isLoading && (
          <div className="message ai loading">
            <div className="message-content">
              <div className="typing-indicator">
                <span></span>
                <span></span>
                <span></span>
              </div>
            </div>
          </div>
        )}
        
        <div ref={messagesEndRef} />
      </div>
      
      <form className="chat-input-form" onSubmit={handleSubmit}>
        <input
          type="text"
          value={input}
          onChange={handleInputChange}
          placeholder="Type your message here..."
          maxLength={16000}
          disabled={isLoading || !apiEndpoint}
        />
        <button type="submit" disabled={isLoading || !apiEndpoint || !input.trim() || input.length > 16000}>
          Send
        </button>
      </form>
    </div>
  );
}

export default Chat;
