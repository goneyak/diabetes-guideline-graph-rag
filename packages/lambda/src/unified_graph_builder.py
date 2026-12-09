#!/usr/bin/env python3
"""
Unified Graph Builder for Diabetes Knowledge Graph

This script processes both the diabetes care chunks and the drug information,
extracts nodes and relationships, creates a unified graph, and dumps it to a file.
"""

import os
import argparse
import hashlib
from copy import deepcopy
import json
import glob
import re
import networkx as nx
from collections import defaultdict
from entity_identity import CATEGORY_TYPES, IDENTITY_VERSION, lexical_key, review_flags, surface_present

class UnifiedGraphBuilder:
    def __init__(self, chunks_dir, drug_file):
        """
        Initialize the Unified Graph Builder
        
        Args:
            chunks_dir (str): Directory containing the processed chunk JSON files
            drug_file (str): Path to the drug information JSON file
        """
        self.chunks_dir = chunks_dir
        self.drug_file = drug_file
        
        # Initialize graph
        self.graph = nx.MultiDiGraph()
        
        # Entity type mapping for better categorization
        self.entity_type_mapping = dict(CATEGORY_TYPES)

        # Co-mentions are represented by Chunk -> Entity MENTIONS edges.
        # They do not establish clinical predicates or their direction.
        
        # Drug relationship mapping
        self.drug_relationship_mapping = {
            'Mechanism': 'HAS_MECHANISM',
            'Indication': 'INDICATED_FOR',
            'Contraindication': 'CONTRAINDICATED_FOR',
            'Interaction': 'INTERACTS_WITH',
            'Warning': 'HAS_WARNING',
            'BoxedWarning': 'HAS_BOXED_WARNING',
            'Ingredient': 'HAS_INGREDIENT',
            'Population': 'USED_IN_POPULATION',
            'PregnancyGuidance': 'HAS_PREGNANCY_GUIDANCE',
            'AdverseEffect': 'HAS_ADVERSE_EFFECT'
        }
    
    @staticmethod
    def _stable_id(prefix, *parts):
        payload = json.dumps(parts, sort_keys=True, ensure_ascii=False,
                             separators=(',', ':'))
        return prefix + hashlib.sha256(payload.encode('utf-8')).hexdigest()

    def _add_relation(self, source, target, kind, evidence, weight=1.0):
        """One edge per directed triple; retain distinct supporting records.

        This method stores evidence; it does not verify clinical predicates.
        Builder call sites use only structural and drug-label-section links.
        """
        if source not in self.graph or target not in self.graph:
            raise ValueError("Relation endpoint missing")
        if not isinstance(evidence, dict) or not evidence:
            raise ValueError("Relation evidence required")
        if 'id' in evidence:
            raise ValueError("Evidence ID is generated, not supplied")
        edge_id = self._stable_id('edge_', source, kind, target)
        evidence_id = self._stable_id('evidence_', evidence)
        record = {'id': evidence_id, **deepcopy(evidence)}
        if self.graph.has_edge(source, target, key=kind):
            attrs = self.graph[source][target][kind]
            if attrs['weight'] != weight:
                raise ValueError("Conflicting relation weight")
            if not any(item['id'] == evidence_id for item in attrs['evidence']):
                attrs['evidence'].append(record)
                attrs['evidence'].sort(key=lambda item: item['id'])
        else:
            self.graph.add_edge(source, target, key=kind, id=edge_id,
                                type=kind, weight=weight, evidence=[record])
        return edge_id

    def load_chunks(self):
        """Read sorted chunk files, preserving explicit IDs and rejecting loss."""
        chunk_files = sorted(glob.glob(os.path.join(self.chunks_dir, "*.json")))
        if not chunk_files:
            raise ValueError("No guideline chunks found")
        chunks, seen = [], set()
        for file_path in chunk_files:
            with open(file_path, 'r', encoding='utf-8') as f:
                chunk = json.load(f)
            if not isinstance(chunk, dict):
                raise ValueError(f"Invalid chunk object: {file_path}")
            filename_id = os.path.splitext(os.path.basename(file_path))[0]
            cid = chunk.get('chunk_id', filename_id)
            if cid != filename_id or cid in seen:
                raise ValueError(f"Chunk ID mismatch or duplicate: {file_path}")
            seen.add(cid)
            chunks.append({**chunk, 'chunk_id': cid})
        print(f"Loaded {len(chunks)} chunks")
        return chunks

    @staticmethod
    def _validate_provenance(chunk):
        """Validate location shape, not source PDF truth; mark legacy explicitly."""
        if 'provenance' not in chunk:
            return {'status': 'legacy_filename_only'}
        p = chunk['provenance']
        if not isinstance(p, dict):
            raise ValueError("Invalid provenance object")
        sha = p.get('document_sha256')
        page, start, end = p.get('page'), p.get('char_start'), p.get('char_end')
        if (not isinstance(sha, str) or not re.fullmatch(r'[0-9a-f]{64}', sha)
                or type(page) is not int or page < 1
                or type(start) is not int or type(end) is not int
                or start < 0 or end - start != len(chunk['text'])
                or p.get('offset_basis') != 'extracted_page_text'):
            raise ValueError("Invalid extracted-page provenance")
        return {**deepcopy(p), 'status': 'reported_extracted_page_location'}

    def load_drug_data(self):
        """Fail closed on unreadable or invalid drug input."""
        with open(self.drug_file, 'r', encoding='utf-8') as f:
            drug_data = json.load(f)
        if not isinstance(drug_data, list) or not drug_data:
            raise ValueError("Drug input must be a non-empty list")
        print(f"Loaded drug data with {len(drug_data)} entries")
        return drug_data

    def process_chunks(self, chunks):
        """Keep source identity, original text, annotation and mention evidence."""
        for chunk in chunks:
            cid, source, text = (chunk.get(k) for k in ('chunk_id', 'source', 'text'))
            if not all(isinstance(x, str) and x.strip() for x in (cid, source, text)):
                raise ValueError("Missing chunk ID, source or text")
            if cid in self.graph:
                raise ValueError(f"Duplicate or colliding chunk ID: {cid}")
            provenance = self._validate_provenance(chunk)
            doc_hash = provenance.get('document_sha256')
            did = self._stable_id('document_', source, doc_hash)
            if did in self.graph and self.graph.nodes[did].get('type') != 'Document':
                raise ValueError(f"Document ID collision: {did}")
            self.graph.add_node(did, type='Document', source=source,
                                title=source, document_sha256=doc_hash)
            attrs = {'type': 'Chunk', 'text': text, 'source': source,
                     'intent': deepcopy(chunk.get('intent', [])),
                     'provenance': provenance}
            if 'annotation' in chunk:
                attrs['annotation'] = deepcopy(chunk['annotation'])
            if 'structure' in chunk:
                attrs['structure'] = deepcopy(chunk['structure'])
            self.graph.add_node(cid, **attrs)
            evidence = {'kind': 'guideline_chunk', 'chunk_id': cid, 'source': source,
                        'provenance': provenance}
            self._add_relation(did, cid, 'CONTAINS', evidence)
            entities = chunk.get('entities', {})
            if not isinstance(entities, dict):
                raise ValueError(f"Invalid entities: {cid}")
            for category, names in sorted(entities.items()):
                if category not in self.entity_type_mapping or not isinstance(names, list):
                    raise ValueError(f"Unknown or invalid entity category: {category}")
                entity_type = self.entity_type_mapping[category]
                for name in names:
                    if not isinstance(name, str) or not name.strip():
                        raise ValueError(f"Invalid entity name: {cid}")
                    key = lexical_key(name, entity_type)
                    eid = self._normalize_entity_id(name, entity_type)
                    if eid not in self.graph:
                        self.graph.add_node(eid, type=entity_type, name=name,
                                            identity_key=key, categories=[category],
                                            category=category, surface_forms=[name])
                    else:
                        node = self.graph.nodes[eid]
                        if node.get('type') != entity_type or node.get('identity_key') != key:
                            raise ValueError(f"Entity ID collision: {eid}")
                        node['surface_forms'] = sorted(set(node['surface_forms']) | {name})
                        node['categories'] = sorted(set(node['categories']) | {category})
                        node['name'] = node['surface_forms'][0]
                        node['category'] = node['categories'][0]
                    flags = review_flags(category, name, entities)
                    if not surface_present(name, text, category):
                        flags.append('surface_not_found_in_chunk')
                    self._add_relation(cid, eid, 'MENTIONS',
                                       {**evidence, 'category': category,
                                        'surface_form': name, 'review_flags': flags})
        # No direct clinical relationships inferred from co-mentions.

    def process_drug_data(self, drug_data):
        """Validate every source record before modifying the graph.

        Preserve existing IDs and labels verbatim. Unknown sections and ID
        collisions fail closed instead of silently discarding information.
        """
        if not isinstance(drug_data, list) or not drug_data:
            raise ValueError("Drug input must be a non-empty list")

        allowed = set(self.drug_relationship_mapping) | {'drug_name'}
        seen = set(self.graph.nodes)
        planned_nodes = []
        planned_edges = []

        def plan_node(node_id, **attrs):
            if node_id in seen:
                raise ValueError(f"Duplicate or colliding drug node ID: {node_id}")
            seen.add(node_id)
            planned_nodes.append((node_id, attrs))

        for row_index, entry in enumerate(drug_data):
            if not isinstance(entry, dict):
                raise ValueError(f"Drug entry {row_index} must be an object")
            unknown = set(entry) - allowed
            if unknown:
                raise ValueError(f"Unmapped drug sections at row {row_index}: {sorted(unknown)}")
            name = entry.get('drug_name')
            if not isinstance(name, str) or not name.strip():
                raise ValueError(f"Invalid drug_name at row {row_index}")
            drug_id = self._normalize_entity_id(name, 'Drug')
            plan_node(drug_id, type='Drug', name=name,
                      identity_key=lexical_key(name, 'Drug'), surface_forms=[name])

            for section, edge_type in self.drug_relationship_mapping.items():
                if section not in entry:
                    continue
                records = entry[section]
                if not isinstance(records, list):
                    raise ValueError(f"Drug section {section} at row {row_index} must be a list")
                for item_index, item in enumerate(records):
                    if not isinstance(item, dict):
                        raise ValueError(f"Invalid {section} record at row {row_index}")
                    item_id, label = item.get('id'), item.get('label')
                    if (not isinstance(item_id, str) or not item_id.strip()
                            or not isinstance(label, str) or not label.strip()):
                        raise ValueError(f"Missing ID or label at row {row_index}, {section}[{item_index}]")
                    plan_node(item_id, type=section, label=label)
                    planned_edges.append((drug_id, item_id, edge_type, {
                        'kind': 'drug_label_section', 'source': os.path.basename(self.drug_file),
                        'drug_name': name, 'record_id': item_id, 'section': section
                    }))

        self.graph.add_nodes_from(planned_nodes)
        for source, target, kind, evidence in planned_edges:
            self._add_relation(source, target, kind, evidence)

    def _normalize_entity_id(self, entity_name, entity_type):
        """Versioned full-length lexical identity; no semantic synonym merge."""
        key = lexical_key(entity_name, entity_type)
        return self._stable_id(entity_type.lower() + '_', IDENTITY_VERSION, entity_type, key)

    def build_graph(self):
        """Build the complete graph"""
        # Load data
        chunks = self.load_chunks()
        drug_data = self.load_drug_data()
        
        # Process data
        self.process_chunks(chunks)
        self.process_drug_data(drug_data)
        
        return self.graph
    
    def export_graph(self):
        """Flat JSON-compatible schema v2; preserve parallel edges and evidence."""
        nodes = []
        for nid, attrs in sorted(self.graph.nodes(data=True)):
            if 'id' in attrs:
                raise ValueError("Node attributes cannot override the native ID")
            nodes.append({'id': nid, **deepcopy(attrs)})
        edges, seen = [], set()
        for source, target, kind, attrs in sorted(self.graph.edges(keys=True, data=True),
                                                  key=lambda e: e[:3]):
            eid = attrs.get('id')
            if (attrs.get('type') != kind or not isinstance(eid, str) or not eid
                    or eid in seen or not attrs.get('evidence')
                    or 'source' in attrs or 'target' in attrs):
                raise ValueError("Untracked or conflicting relation cannot be exported")
            seen.add(eid)
            edges.append({'source': source, 'target': target, **deepcopy(attrs)})
        return {'schema_version': 2, 'identity_version': IDENTITY_VERSION,
                'nodes': nodes, 'edges': edges}

    def save_graph(self, output_file):
        """Write a new artifact only; never overwrite a previous graph."""
        data = self.export_graph()
        # Validate serialization before creating any file.
        payload = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)
        with open(output_file, 'x', encoding='utf-8') as f:
            f.write(payload)
        print(f"Saved graph to {output_file}")

    def generate_statistics(self):
        """Generate statistics about the graph"""
        stats = {
            'total_nodes': self.graph.number_of_nodes(),
            'total_edges': self.graph.number_of_edges(),
            'node_types': defaultdict(int),
            'edge_types': defaultdict(int)
        }
        
        # Count node types
        for _, attrs in self.graph.nodes(data=True):
            node_type = attrs.get('type', 'Unknown')
            stats['node_types'][node_type] += 1
        
        # Count edge types
        for _, _, attrs in self.graph.edges(data=True):
            edge_type = attrs.get('type', 'Unknown')
            stats['edge_types'][edge_type] += 1
        
        return stats
    
    def visualize_graph(self, output_file=None, max_nodes=100):
        """Visualize the graph (limited to max_nodes for readability)"""
        import matplotlib.pyplot as plt
        if self.graph.number_of_nodes() > max_nodes:
            print(f"Graph has {self.graph.number_of_nodes()} nodes, showing a sample of {max_nodes} nodes")
            # Create a subgraph with a sample of nodes
            nodes = list(self.graph.nodes())[:max_nodes]
            subgraph = self.graph.subgraph(nodes)
        else:
            subgraph = self.graph
        
        plt.figure(figsize=(14, 10))
        
        # Define node colors based on type
        node_colors = []
        for node in subgraph.nodes():
            node_type = subgraph.nodes[node].get('type', '')
            if node_type == 'Document':
                node_colors.append('lightblue')
            elif node_type == 'Chunk':
                node_colors.append('lightgreen')
            elif node_type == 'Disease':
                node_colors.append('salmon')
            elif node_type in ['Treatment', 'Medication', 'Drug']:
                node_colors.append('orange')
            elif node_type == 'Symptom':
                node_colors.append('yellow')
            elif node_type == 'AdverseEffect':
                node_colors.append('red')
            elif node_type == 'Mechanism':
                node_colors.append('purple')
            elif node_type == 'Indication':
                node_colors.append('cyan')
            else:
                node_colors.append('lightgray')
        
        # Create layout
        pos = nx.spring_layout(subgraph, seed=42)
        
        # Draw nodes
        nx.draw_networkx_nodes(subgraph, pos, node_color=node_colors, node_size=500, alpha=0.8)
        
        # Draw edges
        nx.draw_networkx_edges(subgraph, pos, width=1.5, alpha=0.7)
        
        # Draw labels
        node_labels = {}
        for node in subgraph.nodes():
            if 'name' in subgraph.nodes[node]:
                node_labels[node] = subgraph.nodes[node]['name']
            elif 'label' in subgraph.nodes[node]:
                # Truncate long labels
                label = subgraph.nodes[node]['label']
                if len(label) > 20:
                    label = label[:20] + '...'
                node_labels[node] = label
            else:
                node_labels[node] = node
        
        nx.draw_networkx_labels(subgraph, pos, labels=node_labels, font_size=8)
        
        plt.title("Unified Diabetes Knowledge Graph")
        plt.axis('off')
        
        if output_file:
            plt.savefig(output_file, dpi=300, bbox_inches='tight')
        
        plt.show()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--chunks-dir', required=True)
    parser.add_argument('--drug-file', default='datasets/diatetic_structured_with_ids.json')
    parser.add_argument('--output', required=True, help='New JSON file; cannot overwrite')
    args = parser.parse_args()
    builder = UnifiedGraphBuilder(args.chunks_dir, args.drug_file)
    builder.build_graph()
    print(json.dumps(builder.generate_statistics(), indent=2))
    builder.save_graph(args.output)


if __name__ == "__main__":
    main()
