import React from 'react';
import './Upload.css';
import SampleGraphDisplay from './SampleGraphDisplay';

function Upload() {
  return (
    <div className="upload-page-container">
      <div className="upload-container">
        <h2>Graph Data Formats</h2>
        <p role="status">Browser upload is not connected to an ingestion service. No file is transmitted or stored here.</p>
        <div className="file-formats">
          <h3>Legacy loader format examples (reference only)</h3>
          <div className="format-container">
            <div className="format">
              <h4>JSON Format</h4>
              <pre>
{`{
  "nodes": [
    {"id": "1", "label": "person", "properties": {"name": "John"}},
    {"id": "2", "label": "person", "properties": {"name": "Jane"}}
  ],
  "edges": [
    {"source": "1", "target": "2", "label": "knows"}
  ]
}`}
              </pre>
            </div>
            
            <div className="format">
              <h4>CSV Format</h4>
              <pre>
{`id,label,name,age
1,person,John,30
2,person,Jane,28

source,target,label,since
1,2,knows,2020`}
              </pre>
            </div>
          </div>
        </div>
        <div className="visualization-container">
          <h3>Sample Knowledge Graph Visualization</h3>
          <SampleGraphDisplay />
        </div>
      </div>
    </div>
  );
}

export default Upload;
