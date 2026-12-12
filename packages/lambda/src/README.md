# Lambda runtime source

Python modules for local graph retrieval, source-grounded generation, graph building, ingestion and experimental Neptune tools.

| Entry point | Purpose |
| --- | --- |
| `chat_handler.py` | Entity extraction, typed matching, source excerpt retrieval and answer generation |
| `local_http_server.py` | Local HTTP API and graph loading |
| `unified_graph_builder.py` | Schema-v2 graph construction |
| `guideline_ingestion.py` | Source preparation and review-gated annotation |
| `graph_processor_handler.py` | Separate legacy Neptune loading path |

See [local testing](../docs/local-testing.md), [setup](../../../docs/setup.md), [architecture](../../../docs/architecture.md) and [sample graph files](../examples/).
