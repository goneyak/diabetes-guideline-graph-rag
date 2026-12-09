#!/usr/bin/env python3
"""
Local HTTP Server for Lambda Functions

This script sets up a local HTTP server that simulates API Gateway and serves
the Lambda functions locally. It loads a graph JSON file (default:
packages/lambda/examples/unified_diabetes_graph.json) into memory and makes it
available to the Lambda handlers.

Usage:
    python local_http_server.py [--port PORT]

Arguments:
    --port PORT - The port to run the server on (default: 3001)
"""

import argparse
import json
import logging
import os
import sys
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, unquote
from pathlib import Path
import re

# Import Lambda handlers
import graph_processor_handler
import chat_handler

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('local_http_server')

# Global variable to store the graph data
GRAPH_DATA = None
PDF_DIR = Path(__file__).resolve().parents[3] / 'datasets' / 'diabetes_care'
MAX_BODY_BYTES = 65536
MAX_GRAPH_LIMIT = 10000

# Make graph data available to chat_handler
chat_handler.GRAPH_DATA = GRAPH_DATA

class MockContext:
    """Mock Lambda context object"""
    def __init__(self):
        self.function_name = "local-test"
        self.memory_limit_in_mb = 128
        self.invoked_function_arn = "arn:aws:lambda:eu-west-1:123456789012:function:local-test"
        self.aws_request_id = "mock-request-id-12345"

class LocalHTTPHandler(BaseHTTPRequestHandler):
    """HTTP request handler for local testing"""
    
    def _set_headers(self, status_code=200, content_type='application/json'):
        """Set the response headers"""
        self.send_response(status_code)
        self.send_header('Content-Type', content_type)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def _json(self, status, payload):
        self._set_headers(status)
        self.wfile.write(json.dumps(payload).encode('utf-8'))

    def do_OPTIONS(self):
        """Handle OPTIONS requests (CORS preflight)"""
        self._set_headers()
        self.wfile.write(b'')
    
    def do_GET(self):
        """Handle GET requests"""
        parsed_url = urlparse(self.path)
        path = parsed_url.path
        query = parse_qs(parsed_url.query, keep_blank_values=True)

        # Serve PDFs out of datasets/diabetes_care
        if path.startswith('/diabetes_care/'):
            filename = unquote(path[len('/diabetes_care/'):])
            if not re.fullmatch(r"dc25s(?:00[1-9]|01[0-7])\.pdf", filename):
                self._json(404, {'error': 'File not found'})
                return
            root = PDF_DIR.resolve()
            file_path = (root / filename).resolve()
            if file_path.parent != root or not file_path.is_file():
                self._json(404, {'error': 'File not found'})
                return
            try:
                content = file_path.read_bytes()
            except OSError:
                self._json(404, {'error': 'File not found'})
                return
            self._set_headers(200, content_type='application/pdf')
            self.wfile.write(content)
            return

        if path == '/health':
            # Health check endpoint
            self._set_headers()
            response = {'status': 'healthy', 'timestamp': time.time()}
            self.wfile.write(json.dumps(response).encode())
            
        elif path == '/api/graph':
            values = query.get('limit', ['100'])
            if (len(values) != 1 or not values[0].isascii()
                    or not values[0].isdigit() or len(values[0]) > 5
                    or not 1 <= int(values[0]) <= MAX_GRAPH_LIMIT):
                self._json(400, {'error': 'limit must be an integer from 1 to 10000'})
                return
            if GRAPH_DATA is None:
                self._json(503, {'error': 'Graph data not loaded'})
                return
            limit = int(values[0])
            nodes = GRAPH_DATA.get('nodes', [])[:limit]
            ids = {n['id'] for n in nodes}
            edges = [e for e in GRAPH_DATA.get('edges', [])
                     if e['source'] in ids and e['target'] in ids][:limit]
            self._json(200, {'nodes': nodes, 'edges': edges,
                             'totalNodes': len(GRAPH_DATA.get('nodes', [])),
                             'totalEdges': len(GRAPH_DATA.get('edges', [])),
                             'limit': limit})

        else:
            # Unknown endpoint
            self._set_headers(404)
            self.wfile.write(json.dumps({'error': 'Not found'}).encode())
    
    def do_POST(self):
        """Handle POST requests"""
        lengths = self.headers.get_all('Content-Length') or []
        if self.headers.get('Transfer-Encoding') or len(lengths) != 1 or not re.fullmatch(r'[0-9]{1,10}', lengths[0]):
            self._json(400, {'error': 'Invalid Content-Length'})
            return
        content_length = int(lengths[0])
        if content_length > MAX_BODY_BYTES:
            self._json(413, {'error': 'Request body too large'})
            return
        try:
            raw = self.rfile.read(content_length)
            if len(raw) != content_length:
                raise ValueError('Incomplete request')
            request_body = json.loads(raw.decode('utf-8')) if raw else {}
            if not isinstance(request_body, dict):
                raise ValueError('Expected JSON object')
        except (ValueError, UnicodeError, RecursionError):
            self._json(400, {'error': 'Invalid JSON object'})
            return

        parsed_url = urlparse(self.path)
        path = parsed_url.path
        
        if path == '/api/chat':
            # Call the chat handler
            event = {
                'body': json.dumps(request_body),
                'httpMethod': 'POST',
                'path': '/api/chat',
                'headers': dict(self.headers),
                'queryStringParameters': {},
                'pathParameters': {},
                'requestContext': {
                    'identity': {
                        'sourceIp': self.client_address[0]
                    }
                }
            }
            
            # Call the Lambda handler
            context = MockContext()
            response = chat_handler.handler(event, context)
            
            # Return the response
            self._set_headers(response.get('statusCode', 200))
            self.wfile.write(response.get('body', '{}').encode())
            
        elif path == '/api/graph/query':
            # Process graph query
            if not GRAPH_DATA:
                self._json(503, {'error': 'Graph data not loaded'})
                return
            
            # Example query processing
            query_type = request_body.get('type', '')
            query_params = request_body.get('params', {})
            if not isinstance(query_params, dict):
                self._json(400, {'error': 'params must be an object'})
                return
            
            if query_type == 'findNodes':
                # Find nodes by type
                node_type = query_params.get('type', '')
                if not isinstance(node_type, str) or not node_type.strip():
                    self._json(400, {'error': 'Missing node type'})
                    return
                nodes = [n for n in GRAPH_DATA.get('nodes', []) if n.get('type') == node_type]
                self._set_headers()
                self.wfile.write(json.dumps({'nodes': nodes}).encode())
                
            elif query_type == 'findConnections':
                # Find connections for a node
                node_id = query_params.get('nodeId', '')
                if not isinstance(node_id, str) or not node_id.strip():
                    self._json(400, {'error': 'Missing nodeId'})
                    return
                connections = []
                
                # Find all edges connected to this node
                for edge in GRAPH_DATA.get('edges', []):
                    if edge.get('source') == node_id or edge.get('target') == node_id:
                        connections.append(edge)
                
                self._set_headers()
                self.wfile.write(json.dumps({'connections': connections}).encode())
                
            else:
                self._set_headers(400)
                self.wfile.write(json.dumps({'error': 'Unknown query type'}).encode())
        
        elif path == '/api/graph/upload':
            # There is no real browser ingestion path. Never claim that a
            # supplied payload was persisted or processed using a mock graph.
            self._json(501, {'error': 'Graph upload is not implemented in the local API'})

        else:
            # Unknown endpoint
            self._set_headers(404)
            self.wfile.write(json.dumps({'error': 'Not found'}).encode())

def load_graph_data(file_path):
    """
    Load the graph data from the JSON file
    
    Args:
        file_path (str): Path to the JSON file
        
    Returns:
        dict: The graph data
    """
    logger.info(f"Loading graph data from {file_path}")
    try:
        if file_path.lower().endswith('.csv'):
            with open(file_path, 'r') as f:
                file_content = f.read()
            nodes, edges = graph_processor_handler.parse_csv_graph(file_content)
            data = {'nodes': nodes, 'edges': edges}
        else:
            with open(file_path, 'r') as f:
                data = json.load(f)
        
        # Never expose legacy type-inferred clinical edges in the local graph API.
        data = chat_handler.safe_graph_view(data)
        num_nodes = len(data.get('nodes', []))
        num_edges = len(data.get('edges', []))
        logger.info(f"Loaded {num_nodes} nodes and {num_edges} edges")
        return data
    except Exception as e:
        logger.error(f"Error loading graph data: {str(e)}")
        return None

def run_server(port, host='127.0.0.1'):
    """
    Run the HTTP server
    
    Args:
        port (int): The port to run the server on
    """
    server_address = (host, port)
    httpd = HTTPServer(server_address, LocalHTTPHandler)
    logger.info(f"Starting server on port {port}")
    logger.info("  - GET  /health")
    logger.info("  - GET  /api/graph")
    logger.info("  - POST /api/chat")
    logger.info("  - POST /api/graph/query")
    logger.info("  - POST /api/graph/upload (not implemented; 501)")
    logger.info("  - GET  /diabetes_care/<file>.pdf")
    httpd.serve_forever()

def main():
    """Main function"""
    default_graph_file = os.path.normpath(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'examples', 'unified_diabetes_graph.json')
    )

    parser = argparse.ArgumentParser(description='Run a local HTTP server for Lambda functions')
    parser.add_argument('--port', type=int, default=3001, help='Port to run the server on')
    parser.add_argument('--host', default='127.0.0.1', help='Bind address (local only by default)')
    parser.add_argument('--graph-file', type=str, default=default_graph_file,
                        help='Path to the graph data file')
    args = parser.parse_args()
    
    os.environ['NEPTUNE_ENDPOINT'] = 'localhost'
    os.environ['NEPTUNE_PORT'] = '8182'
    
    global GRAPH_DATA
    GRAPH_DATA = load_graph_data(args.graph_file)
    
    if not GRAPH_DATA:
        logger.error(f"Failed to load graph data from {args.graph_file}")
        sys.exit(1)
    
    chat_handler.GRAPH_DATA = GRAPH_DATA
    logger.info("Graph data made available to chat handler")
    
    run_server(args.port, args.host)

if __name__ == "__main__":
    main()
