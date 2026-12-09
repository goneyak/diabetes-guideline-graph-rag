import React from 'react';
import GraphDisplay from './GraphDisplay';
import './SampleGraphDisplay.css';

// Synthetic UI fixture, not a clinical statement or extracted evidence.
const sampleGraph = {
  nodes: [
    {id: 'document', type: 'Document', name: 'Example guideline document'},
    {id: 'chunk', type: 'Chunk', text: 'Illustrative excerpt (not clinical evidence).'},
    {id: 'entity', type: 'Disease', name: 'Example condition'}
  ],
  edges: [
    {source: 'document', target: 'chunk', type: 'CONTAINS'},
    {source: 'chunk', target: 'entity', type: 'MENTIONS'}
  ]
};

export default function SampleGraphDisplay() {
  return <div>
    <p>Illustrative structure only. A mention does not establish a clinical relationship.</p>
    <GraphDisplay graphData={sampleGraph} />
  </div>;
}
