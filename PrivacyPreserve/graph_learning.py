import networkx as nx
import numpy as np
import time
import threading
from datetime import datetime
from graph_privacy import SecureGraphNN, GraphPrivacyLayer
from cloud_environment import SecureCloudComputing, FederatedLearning, SecureMultiPartyComputation

class GraphLearningManager:
    def __init__(self):
        """Initialize the graph learning system with privacy preservation."""
        self.graph_nn = SecureGraphNN(input_dim=10, hidden_dim=16)
        self.cloud_computing = SecureCloudComputing()
        self.federated_learning = FederatedLearning()
        self.secure_computation = SecureMultiPartyComputation()
        self.streaming_enabled = False
    
    def create_example_graph(self) -> nx.Graph:
        """Create an example graph from the data."""
        G = nx.Graph()
        
        # Add nodes with features
        for i in range(10):
            G.add_node(i, features=np.random.randn(10))
        
        # Add edges (example: circular graph with some random connections)
        for i in range(10):
            G.add_edge(i, (i + 1) % 10)
            if np.random.random() > 0.7:
                random_node = np.random.randint(0, 10)
                if random_node != i:
                    G.add_edge(i, random_node)
        
        return G
    
    def process_graph_securely(self, graph: nx.Graph, progress_callback=None) -> dict:
        """Process graph data with privacy preservation in real-time.

        Accepts an optional progress_callback(stage: str, payload: dict) that will be
        called at several stages with streaming updates for real-time visualization.
        The method now emits an initial graph structure (nodes, edges, positions)
        and returns a `graph_json` field with node embeddings to enable client-side rendering.
        """
        # Extract node features
        if progress_callback:
            progress_callback('extracting_features', {'nodes': len(graph.nodes()), 'timestamp': datetime.now().isoformat()})
        features = np.array([graph.nodes[node]['features'] for node in graph.nodes()])

        # Compute initial layout positions (JSON-serializable)
        try:
            positions = nx.spring_layout(graph)
            positions_json = {str(n): [float(positions[n][0]), float(positions[n][1])] for n in positions}
        except Exception:
            positions_json = {str(n): [0.0, 0.0] for n in graph.nodes()}

        # Emit graph structure early for client-side incremental rendering
        if progress_callback:
            progress_callback('created_graph', {
                'nodes': list(map(str, graph.nodes())),
                'edges': [[str(u), str(v)] for u, v in graph.edges()],
                'positions': positions_json,
                'timestamp': datetime.now().isoformat(),
                'status': 'created'
            })

        # Apply secure graph neural network with real-time streaming
        if progress_callback:
            progress_callback('applying_gnn', {'status': 'processing', 'timestamp': datetime.now().isoformat(), 'progress': 0})
        private_graph, secure_embeddings = self.graph_nn.forward(graph, features)
        if progress_callback:
            # Send embeddings per node (serialized)
            emb_list = secure_embeddings.tolist() if hasattr(secure_embeddings, 'tolist') else [list(map(float, e)) for e in secure_embeddings]
            progress_callback('applying_gnn', {'status': 'completed', 'embedding_shape': str(secure_embeddings.shape), 'timestamp': datetime.now().isoformat(), 'progress': 25, 'embeddings': emb_list})

        # Generate secret shares for distributed computation
        if progress_callback:
            progress_callback('generating_shares', {'status': 'processing', 'timestamp': datetime.now().isoformat(), 'progress': 25})
        shares = self.secure_computation.generate_secret_shares(secure_embeddings)
        if progress_callback:
            progress_callback('generating_shares', {'status': 'completed', 'num_shares': len(shares), 'timestamp': datetime.now().isoformat(), 'progress': 50})

        # Distribute computation across cloud nodes with real-time updates
        if progress_callback:
            progress_callback('distributing_computation', {'status': 'starting', 'timestamp': datetime.now().isoformat(), 'progress': 50})
        self.cloud_computing.start_nodes()
        distributed_results = self.cloud_computing.distribute_computation(shares)
        if progress_callback:
            progress_callback('distributing_computation', {'status': 'processing', 'timestamp': datetime.now().isoformat(), 'progress': 75})
        self.cloud_computing.stop_nodes()
        if progress_callback:
            progress_callback('distributing_computation', {'status': 'completed', 'timestamp': datetime.now().isoformat(), 'progress': 75})

        # Reconstruct results
        if progress_callback:
            progress_callback('reconstructing', {'status': 'processing', 'timestamp': datetime.now().isoformat(), 'progress': 75})
        final_embeddings = self.secure_computation.reconstruct_secret(distributed_results)
        if progress_callback:
            final_emb_list = final_embeddings.tolist() if hasattr(final_embeddings, 'tolist') else [list(map(float, e)) for e in final_embeddings]
            progress_callback('reconstructing', {'status': 'completed', 'final_shape': str(final_embeddings.shape), 'timestamp': datetime.now().isoformat(), 'progress': 100, 'final_embeddings': final_emb_list})

        # Prepare a lightweight graph JSON for client-side rendering (no raw sensitive features)
        graph_json = {
            'nodes': [str(n) for n in graph.nodes()],
            'edges': [[str(u), str(v)] for u, v in graph.edges()],
            'positions': positions_json,
            'embeddings': final_emb_list
        }

        return {
            'original_nodes': len(graph.nodes()),
            'original_edges': len(graph.edges()),
            'private_nodes': len(private_graph.nodes()),
            'private_edges': len(private_graph.edges()),
            'embedding_dim': final_embeddings.shape[1] if len(final_embeddings.shape) > 1 else 0,
            'privacy_level': self.graph_nn.privacy_layer.differential_privacy.epsilon,
            'timestamp': datetime.now().isoformat(),
            'graph_json': graph_json
        }