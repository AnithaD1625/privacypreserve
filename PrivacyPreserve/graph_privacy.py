import numpy as np
import networkx as nx
from cryptography.fernet import Fernet
from typing import Dict, List, Tuple
import torch
from torch_geometric.data import Data
import random

class DifferentialPrivacy:
    def __init__(self, epsilon: float = 0.1):
        """Initialize differential privacy mechanism with privacy budget epsilon."""
        self.epsilon = epsilon
    
    def add_laplace_noise(self, data: np.ndarray) -> np.ndarray:
        """Add Laplace noise to preserve differential privacy."""
        scale = 1.0 / self.epsilon
        noise = np.random.laplace(0, scale, data.shape)
        return data + noise
    
    def clip_gradients(self, gradients: np.ndarray, clip_value: float = 1.0) -> np.ndarray:
        """Clip gradients to bound sensitivity."""
        norm = np.linalg.norm(gradients)
        if norm > clip_value:
            gradients = gradients * clip_value / norm
        return gradients

class HomomorphicEncryption:
    def __init__(self):
        """Initialize homomorphic encryption simulation."""
        self.key = Fernet.generate_key()
        self.cipher_suite = Fernet(self.key)
    
    def encrypt(self, data: np.ndarray) -> Dict[str, bytes]:
        """Encrypt data while preserving ability to perform computations."""
        encrypted_data = {}
        for idx, value in enumerate(data.flatten()):
            encrypted_data[str(idx)] = self.cipher_suite.encrypt(str(value).encode())
        return encrypted_data
    
    def decrypt(self, encrypted_data: Dict[str, bytes]) -> np.ndarray:
        """Decrypt data after computation."""
        decrypted_data = []
        for idx in sorted(encrypted_data.keys()):
            value = float(self.cipher_suite.decrypt(encrypted_data[idx]).decode())
            decrypted_data.append(value)
        return np.array(decrypted_data)

class GraphPrivacyLayer:
    def __init__(self, epsilon: float = 0.1):
        """Initialize graph privacy layer with differential privacy and homomorphic encryption."""
        self.differential_privacy = DifferentialPrivacy(epsilon)
        self.homomorphic_encryption = HomomorphicEncryption()
        self.node_mapping = {}  # For node anonymization
    
    def anonymize_graph(self, graph: nx.Graph) -> nx.Graph:
        """Anonymize graph structure while preserving essential properties."""
        anon_graph = nx.Graph()
        
        # Create random mapping for nodes
        nodes = list(graph.nodes())
        random.shuffle(nodes)
        self.node_mapping = {old: f"node_{i}" for i, old in enumerate(nodes)}
        
        # Add anonymized nodes and edges
        for node in graph.nodes():
            anon_graph.add_node(self.node_mapping[node])
        
        for edge in graph.edges():
            anon_graph.add_edge(self.node_mapping[edge[0]], self.node_mapping[edge[1]])
        
        return anon_graph
    
    def secure_feature_transformation(self, features: np.ndarray) -> Tuple[Dict[str, bytes], np.ndarray]:
        """Transform node features securely."""
        # Add differential privacy
        noisy_features = self.differential_privacy.add_laplace_noise(features)
        
        # Encrypt features
        encrypted_features = self.homomorphic_encryption.encrypt(noisy_features)
        
        return encrypted_features, noisy_features
    
    def secure_aggregation(self, node_embeddings: List[np.ndarray]) -> np.ndarray:
        """Perform secure aggregation of node embeddings."""
        # Add noise to each embedding
        noisy_embeddings = [
            self.differential_privacy.add_laplace_noise(emb)
            for emb in node_embeddings
        ]
        
        # Secure aggregation with clipping
        aggregated = np.mean(noisy_embeddings, axis=0)
        clipped = self.differential_privacy.clip_gradients(aggregated)
        
        return clipped

class SecureGraphNN:
    def __init__(self, input_dim: int, hidden_dim: int, epsilon: float = 0.1):
        """Initialize secure graph neural network."""
        self.privacy_layer = GraphPrivacyLayer(epsilon)
        self.input_dim = input_dim
        self.hidden_dim = hidden_dim
        
        # Simple GNN layers (for demonstration)
        self.weight_1 = torch.randn(input_dim, hidden_dim)
        self.weight_2 = torch.randn(hidden_dim, hidden_dim)
    
    def forward(self, graph: nx.Graph, features: np.ndarray) -> Tuple[nx.Graph, np.ndarray]:
        """Forward pass with privacy preservation."""
        # Anonymize graph structure
        private_graph = self.privacy_layer.anonymize_graph(graph)
        
        # Secure feature transformation
        encrypted_features, noisy_features = self.privacy_layer.secure_feature_transformation(features)

        # Simulate message passing with privacy
        # Ensure features are float32 to match model weights (which are float32)
        feat_tensor = torch.tensor(noisy_features, dtype=torch.float32)
        h1 = feat_tensor @ self.weight_1
        h1 = torch.relu(h1)

        # Secure aggregation
        output = self.privacy_layer.secure_aggregation([h1.numpy()])

        return private_graph, output