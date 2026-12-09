import React, { useState, useEffect, useRef, useMemo } from 'react';
import cytoscape from 'cytoscape';
import panzoom from 'cytoscape-panzoom';
import coseBilkent from 'cytoscape-cose-bilkent';
import {graphElements, validateGraph} from '../apiContract';

cytoscape.use(panzoom);
cytoscape.use(coseBilkent);

export default function GraphDisplay({ graphData, apiEndpoint }) {
  const [view, setView] = useState(null);
  const [selected, setSelected] = useState(null);
  const containerRef = useRef(null);
  const cyRef = useRef(null);

  const elements = useMemo(() => graphElements(graphData, apiEndpoint), [graphData, apiEndpoint]);

  // Initialize / destroy Cytoscape when view === 'graph'
  useEffect(() => {
    if (view !== 'graph' || !elements.length || !containerRef.current) return;

    if (cyRef.current) {
      cyRef.current.destroy();
      cyRef.current = null;
    }

    const cy = cytoscape({
      container: containerRef.current,
      elements,
      style: [
        {
          selector: 'node',
          style: {
            shape: 'roundrectangle',
            label: 'data(label)',
            'text-wrap': 'wrap',
            'text-max-width': '80px',
            width: '100px',
            height: 'label',
            'text-valign': 'center',
            'text-halign': 'center',
            'font-size': '8px',
            color: '#fff',
            'background-color': '#1b273c',
            padding: '4px'
          }
        },
        {
          selector: 'node.custom-selected',
          style: {
            'background-color': '#bbb',
            color: '#000'
          }
        },
        {
          selector: 'edge',
          style: {
            width: 2,
            'line-color': '#555',
            opacity: 0.8,
            label: 'data(relation)',
            'font-size': '6px',
            'text-rotation': 'autorotate',
            'curve-style': 'bezier',
            'text-margin-y': -6
          }
        }
      ],
      layout: {
        name: 'cose-bilkent',
        fit: true,
        padding: 20,
        animate: false,
        idealEdgeLength: 150,
        nodeDimensionsIncludeLabels: true,
        avoidOverlap: true,
        avoidOverlapPadding: 10,
        spacingFactor: 1.2,
        gravity: 1.0,
        gravityRange: 3.8,
        numIter: 1000,
        tile: true
      },
      wheelSensitivity: 0.2,
      boxSelectionEnabled: false
    });

    cy.panzoom({ slider: true, zoomFactor: 0.05 });
    cy.fit();

    cy.on('tap', 'node', evt => {
      const node = evt.target;
      const wasSelected = node.hasClass('custom-selected');
      cy.nodes().removeClass('custom-selected');
      if (wasSelected) {
        setSelected(null);
        return;
      }
      node.addClass('custom-selected');
      const data = node.data();
      const related = cy.edges().filter(e =>
        e.data('source') === data.id || e.data('target') === data.id
      ).map(e => e.data('record'));
      setSelected({node: data.record, edges: related, url: data.url});
    });
    cy.on('tap', evt => {
      if (evt.target === cy) {
        cy.nodes().removeClass('custom-selected');
        setSelected(null);
      }
    });
    cyRef.current = cy;
    return () => {
      cy.panzoom('destroy');
      cy.destroy();
      cyRef.current = null;
    };
  }, [view, elements]);

  if (!validateGraph(graphData)) return null;

  return (
    <div className="graph-display">
      <h4>Knowledge Graph Data</h4>
      <p>
        This response includes a knowledge graph with{' '}
        <strong>{graphData.nodes.length}</strong> nodes and{' '}
        <strong>{graphData.edges.length}</strong> edges.
      </p>

      <div className="graph-controls">
        <button onClick={() => {setSelected(null); setView('json');}}>Show JSON</button>
        <button onClick={() => {if (view !== 'graph') setSelected(null); setView('graph');}}>Show Graph</button>
      </div>

      {view === 'json' && (
        <pre className="graph-data">
          {JSON.stringify(graphData, null, 2)}
        </pre>
      )}

      {view === 'graph' && (
        <>
          <div ref={containerRef} className="graph-container" />
          <div className="graph-node-info">
            {selected && <>
              <pre>{JSON.stringify({node: selected.node, edges: selected.edges}, null, 2)}</pre>
              {selected.url && <a href={selected.url} target="_blank" rel="noopener noreferrer">Open source doc</a>}
            </>}
          </div>
        </>
      )}
    </div>
  );
}
