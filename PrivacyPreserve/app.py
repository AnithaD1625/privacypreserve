# app.py
# Required packages to install via pip:
# pip install pandas matplotlib cryptography flask flask-cors networkx torch torch_geometric numpy sklearn python-socketio

import matplotlib
matplotlib.use('Agg')
import pandas as pd
import matplotlib.pyplot as plt
from cryptography.fernet import Fernet
from io import BytesIO
import base64
from flask import Flask, jsonify, send_file
from flask_cors import CORS
from flask_socketio import SocketIO, emit, join_room, leave_room
import random
import os
from datetime import datetime
import time
try:
    from graph_learning import GraphLearningManager
    GRAPH_LEARNING_IMPORT_ERROR = None
except Exception as e:
    # If graph learning dependencies (torch / torch_geometric) are missing, allow the app to start
    GraphLearningManager = None
    GRAPH_LEARNING_IMPORT_ERROR = str(e)

# Lightweight mock fallback used for demo/testing when graph learning libs are not installed
if GraphLearningManager is None:
    class MockGraphLearningManager:
        """A small mock manager that simulates graph creation and step-wise processing
        so the real-time demo works without installing torch / torch_geometric."""
        def __init__(self):
            pass

        def create_example_graph(self):
            G = nx.Graph()
            for i in range(8):
                G.add_node(i, features=np.random.randn(10))
            for i in range(8):
                G.add_edge(i, (i + 1) % 8)
                if np.random.random() > 0.7:
                    random_node = np.random.randint(0, 8)
                    if random_node != i:
                        G.add_edge(i, random_node)
            return G

        def process_graph_securely(self, graph, progress_callback=None):
            # Initial graph structure and positions
            positions = nx.spring_layout(graph)
            positions_json = {str(n): [float(positions[n][0]), float(positions[n][1])] for n in positions}
            if progress_callback:
                progress_callback('created_graph', {
                    'nodes': list(map(str, graph.nodes())),
                    'edges': [[str(u), str(v)] for u, v in graph.edges()],
                    'positions': positions_json,
                    'timestamp': datetime.now().isoformat(),
                    'status': 'created'
                })
            time.sleep(0.2)

            # Simulate GNN processing and emit embeddings
            if progress_callback:
                progress_callback('applying_gnn', {'status': 'processing', 'timestamp': datetime.now().isoformat(), 'progress': 10})
            emb = np.random.randn(len(graph.nodes()), 8)
            time.sleep(0.2)
            if progress_callback:
                progress_callback('applying_gnn', {'status': 'completed', 'embedding_shape': str(emb.shape), 'timestamp': datetime.now().isoformat(), 'progress': 25, 'embeddings': emb.tolist()})
                progress_callback('generating_shares', {'status': 'processing', 'timestamp': datetime.now().isoformat(), 'progress': 25})
            time.sleep(0.2)
            if progress_callback:
                progress_callback('generating_shares', {'status': 'completed', 'num_shares': 3, 'timestamp': datetime.now().isoformat(), 'progress': 50})
                progress_callback('distributing_computation', {'status': 'processing', 'timestamp': datetime.now().isoformat(), 'progress': 75})
            time.sleep(0.2)
            if progress_callback:
                progress_callback('distributing_computation', {'status': 'completed', 'timestamp': datetime.now().isoformat(), 'progress': 75})
                progress_callback('reconstructing', {'status': 'processing', 'timestamp': datetime.now().isoformat(), 'progress': 90})
            time.sleep(0.2)

            final_emb = emb + np.random.randn(*emb.shape) * 0.01
            if progress_callback:
                progress_callback('reconstructing', {'status': 'completed', 'final_shape': str(final_emb.shape), 'timestamp': datetime.now().isoformat(), 'progress': 100, 'final_embeddings': final_emb.tolist()})

            graph_json = {
                'nodes': [str(n) for n in graph.nodes()],
                'edges': [[str(u), str(v)] for u, v in graph.edges()],
                'positions': positions_json,
                'embeddings': final_emb.tolist()
            }

            return {
                'original_nodes': len(graph.nodes()),
                'original_edges': len(graph.edges()),
                'graph_json': graph_json,
                'timestamp': datetime.now().isoformat()
            }
    # Use mock as the GraphLearningManager implementation for demo when real libs are missing
    GraphLearningManager = MockGraphLearningManager
import networkx as nx
import numpy as np

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Initialize SocketIO (use threading mode to avoid adding async deps for now)
socketio = SocketIO(app, cors_allowed_origins='*', async_mode='threading')


def _run_graph_background(graph_manager, socketio_instance):
    """Real-time background task that streams graph processing with live updates."""
    try:
        # Create example graph and notify clients in real-time
        example_graph = graph_manager.create_example_graph()
        socketio_instance.emit('graph_progress', {
            'event': 'graph_created', 
            'nodes': len(example_graph.nodes()), 
            'edges': len(example_graph.edges()),
            'timestamp': datetime.now().isoformat()
        })

        # Run processing with real-time progress callbacks
        def _progress_cb(stage, payload):
            socketio_instance.emit('graph_progress', {
                'event': stage, 
                **payload
            })

        results = graph_manager.process_graph_securely(example_graph, progress_callback=_progress_cb)

        # Emit final result as JSON (client will render graph based on JSON). Keep image fallback for compatibility.
        if isinstance(results, dict) and 'graph_json' in results:
            socketio_instance.emit('graph_result', {
                'event': 'completed',
                'graph_json': results['graph_json'],
                'graph_stats': results,
                'timestamp': datetime.now().isoformat()
            })
        else:
            # Fallback to image-based visualization (legacy)
            plt.figure(figsize=(10, 8))
            pos = nx.spring_layout(example_graph)
            nx.draw(example_graph, pos, node_color='lightblue', node_size=500, with_labels=True, font_size=10, font_weight='bold')
            plt.title("Privacy-Preserved Graph Structure")
            buf = BytesIO()
            plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
            buf.seek(0)
            plt.close()
            graph_image = base64.b64encode(buf.read()).decode('utf-8')

            socketio_instance.emit('graph_result', {
                'event': 'completed', 
                'graph_visualization': graph_image, 
                'graph_stats': results,
                'timestamp': datetime.now().isoformat()
            })
    except Exception as e:
        socketio_instance.emit('graph_error', {'event': 'error', 'message': str(e), 'timestamp': datetime.now().isoformat()})


# Graph Learning endpoint
@app.route('/api/graph_learning', methods=['GET'])
def process_graph_learning():
    try:
        # If GraphLearningManager failed to import (missing torch / torch_geometric), return a helpful error
        if GraphLearningManager is None:
            return jsonify({
                'status': 'error',
                'message': 'Graph learning dependencies missing. Install torch and torch_geometric. Import error: {}'.format(GRAPH_LEARNING_IMPORT_ERROR)
            })

        # Initialize graph learning manager and start real-time background task
        graph_manager = GraphLearningManager()
        socketio.start_background_task(_run_graph_background, graph_manager, socketio)

        return jsonify({'status': 'started', 'timestamp': datetime.now().isoformat()})

    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

# WebSocket event for real-time graph processing
@socketio.on('start_graph_learning')
def handle_start_graph_learning():
    """WebSocket endpoint for starting real-time graph learning."""
    try:
        if GraphLearningManager is None:
            emit('graph_error', {
                'event': 'error',
                'message': 'Graph learning dependencies missing. Install torch and torch_geometric.',
                'timestamp': datetime.now().isoformat()
            })
            return

        graph_manager = GraphLearningManager()
        socketio.start_background_task(_run_graph_background, graph_manager, socketio)
        emit('graph_started', {'event': 'started', 'timestamp': datetime.now().isoformat()})
    except Exception as e:
        emit('graph_error', {'event': 'error', 'message': str(e), 'timestamp': datetime.now().isoformat()})

# Generate encryption key
key = Fernet.generate_key()
fernet = Fernet(key)

# Function to create bank dataset with 10 rows
def create_bank_dataset():
    data = {
        'customer_id': list(range(1, 11)),
        'name': [f'Customer {i}' for i in range(1, 11)],
        'account_number': [str(random.randint(100000, 999999)) for _ in range(10)],  # sensitive
        'balance': [random.randint(1000, 100000) for _ in range(10)]  # sensitive
    }
    return pd.DataFrame(data)

# Function to create hospital dataset with 10 rows
def create_hospital_dataset():
    medical_conditions = ['Healthy', 'Flu', 'Broken Arm', 'Diabetes', 'Hypertension', 'Allergy', 'Injury', 'Cold', 'Migraine', 'Anxiety']
    data = {
        'patient_id': list(range(1, 11)),
        'name': [f'Patient {i}' for i in range(1, 11)],
        'medical_record': random.choices(medical_conditions, k=10),  # sensitive
        'age': [random.randint(20, 60) for _ in range(10)]
    }
    return pd.DataFrame(data)

# Function to encrypt sensitive columns
def encrypt_sensitive(df, sensitive_cols):
    encrypted_df = df.copy()
    for col in sensitive_cols:
        encrypted_df[col] = encrypted_df[col].apply(lambda x: fernet.encrypt(str(x).encode()).decode())
    return encrypted_df

# Function to generate matplotlib bar graph as base64
def generate_bar_graph(df, cols, title, is_encrypted=False):
    fig, ax = plt.subplots(figsize=(10, 6))
    for col in cols:
        if is_encrypted:
            # For encrypted, plot lengths of encrypted strings
            lengths = df[col].apply(len)
            ax.bar([f"{i}-{col}" for i in df.index], lengths, label=f'{col} (encrypted length)')
        else:
            # For sensitive (original), assume numeric where possible, else lengths
            if pd.api.types.is_numeric_dtype(df[col]):
                ax.bar([f"{i}-{col}" for i in df.index], df[col], label=f'{col} (original)')
            else:
                lengths = df[col].apply(len)
                ax.bar([f"{i}-{col}" for i in df.index], lengths, label=f'{col} (length)')
    ax.set_title(title, fontsize=14, fontweight='bold')
    ax.set_xlabel('Data Points')
    ax.set_ylabel('Values / Lengths')
    ax.legend()
    ax.tick_params(axis='x', rotation=45)
    plt.tight_layout()
    
    buf = BytesIO()
    fig.savefig(buf, format='png', dpi=100, bbox_inches='tight')
    buf.seek(0)
    plt.close(fig)
    return base64.b64encode(buf.read()).decode('utf-8')

# Function to generate pie graph for sensitive proportion
def generate_pie_graph(df, sensitive_cols, title):
    fig, ax = plt.subplots(figsize=(8, 6))
    sizes = [len(sensitive_cols), len(df.columns) - len(sensitive_cols)]
    labels = ['Sensitive Columns', 'Non-Sensitive Columns']
    colors = ['#ff6b6b', '#4ecdc4']
    ax.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=90, colors=colors, shadow=True)
    ax.axis('equal')
    ax.set_title(title, fontsize=14, fontweight='bold')
    
    buf = BytesIO()
    fig.savefig(buf, format='png', dpi=100, bbox_inches='tight')
    buf.seek(0)
    plt.close(fig)
    return base64.b64encode(buf.read()).decode('utf-8')

# API endpoint to get all data
@app.route('/api/get_data', methods=['GET'])
def get_data():
    try:
        # Bank Data
        bank_df = create_bank_dataset()
        bank_sensitive = ['account_number', 'balance']
        bank_encrypted_df = encrypt_sensitive(bank_df, bank_sensitive)
        
        bank_original_html = bank_df.to_html(classes='table table-striped', index=False, border=0)
        bank_encrypted_html = bank_encrypted_df.to_html(classes='table table-striped', index=False, border=0)
        
        bank_sensitive_bar = generate_bar_graph(bank_df, bank_sensitive, 'Bank Sensitive Data (Original)', is_encrypted=False)
        bank_encrypted_bar = generate_bar_graph(bank_encrypted_df, bank_sensitive, 'Bank Encrypted Data (String Lengths)', is_encrypted=True)
        bank_pie = generate_pie_graph(bank_df, bank_sensitive, 'Bank Data: Sensitive vs Non-Sensitive Columns')
        
        # Hospital Data
        hospital_df = create_hospital_dataset()
        hospital_sensitive = ['medical_record']
        hospital_encrypted_df = encrypt_sensitive(hospital_df, hospital_sensitive)
        
        hospital_original_html = hospital_df.to_html(classes='table table-striped', index=False, border=0)
        hospital_encrypted_html = hospital_encrypted_df.to_html(classes='table table-striped', index=False, border=0)
        
        hospital_sensitive_bar = generate_bar_graph(hospital_df, hospital_sensitive, 'Hospital Sensitive Data (Original)', is_encrypted=False)
        hospital_encrypted_bar = generate_bar_graph(hospital_encrypted_df, hospital_sensitive, 'Hospital Encrypted Data (String Lengths)', is_encrypted=True)
        hospital_pie = generate_pie_graph(hospital_df, hospital_sensitive, 'Hospital Data: Sensitive vs Non-Sensitive Columns')
        
        return jsonify({
            'status': 'success',
            'bank_original': bank_original_html,
            'bank_encrypted': bank_encrypted_html,
            'bank_sensitive_bar': bank_sensitive_bar,
            'bank_encrypted_bar': bank_encrypted_bar,
            'bank_pie': bank_pie,
            'hospital_original': hospital_original_html,
            'hospital_encrypted': hospital_encrypted_html,
            'hospital_sensitive_bar': hospital_sensitive_bar,
            'hospital_encrypted_bar': hospital_encrypted_bar,
            'hospital_pie': hospital_pie
        })
    
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

# Serve the main UI
@app.route('/')
def serve_ui():
    try:
        # Get the absolute path to index.html
        current_dir = os.path.dirname(os.path.abspath(__file__))
        index_path = os.path.join(current_dir, 'index.html')
        
        print(f"Looking for index.html at: {index_path}")
        
        if os.path.exists(index_path):
            return send_file(index_path)
        else:
            return f"""
            <html>
                <body>
                    <h1>Error: index.html not found</h1>
                    <p>Current directory: {current_dir}</p>
                    <p>Looking for: {index_path}</p>
                    <p>Files in directory: {os.listdir(current_dir)}</p>
                </body>
            </html>
            """
    except Exception as e:
        return f"""
        <html>
            <body>
                <h1>Error loading UI</h1>
                <p>{str(e)}</p>
            </body>
        </html>
        """

# Health check endpoint
@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({'status': 'healthy', 'message': 'Flask server is running!', 'timestamp': datetime.now().isoformat()})

# WebSocket connection events
@socketio.on('connect')
def handle_connect():
    """Handle WebSocket client connection."""
    emit('connection_response', {'data': 'Connected to real-time server', 'timestamp': datetime.now().isoformat()})

@socketio.on('disconnect')
def handle_disconnect():
    """Handle WebSocket client disconnection."""
    print('Client disconnected')

@socketio.on_error()
def error_handler(e):
    """Handle WebSocket errors."""
    emit('error', {'message': str(e), 'timestamp': datetime.now().isoformat()})

# Synchronous Graph Learning endpoint (for debugging)
@app.route('/api/graph_learning_sync', methods=['GET'])
def process_graph_learning_sync():
    try:
        # If GraphLearningManager failed to import (missing torch / torch_geometric), return a helpful error
        if GraphLearningManager is None:
            return jsonify({
                'status': 'error',
                'message': 'Graph learning dependencies missing. Install torch and torch_geometric. Import error: {}'.format(GRAPH_LEARNING_IMPORT_ERROR)
            })

        # Initialize graph learning manager
        graph_manager = GraphLearningManager()
        
        # Create and process example graph
        example_graph = graph_manager.create_example_graph()
        results = graph_manager.process_graph_securely(example_graph)

        # If the result contains JSON graph, return it for client-side rendering
        if isinstance(results, dict) and 'graph_json' in results:
            return jsonify({
                'status': 'success',
                'graph_json': results['graph_json'],
                'graph_stats': results,
                'timestamp': datetime.now().isoformat()
            })

        # Fallback to image-based response for legacy clients
        plt.figure(figsize=(10, 8))
        pos = nx.spring_layout(example_graph)
        nx.draw(example_graph, pos, node_color='lightblue', 
                node_size=500, with_labels=True,
                font_size=10, font_weight='bold')
        plt.title("Privacy-Preserved Graph Structure")
        
        # Save graph visualization
        buf = BytesIO()
        plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
        buf.seek(0)
        plt.close()
        graph_image = base64.b64encode(buf.read()).decode('utf-8')
        
        return jsonify({
            'status': 'success',
            'graph_visualization': graph_image,
            'graph_stats': results,
            'timestamp': datetime.now().isoformat()
        })
    
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e), 'timestamp': datetime.now().isoformat()})

if __name__ == '__main__':
    print("Starting Flask-SocketIO real-time server...")
    print("Access the application at: http://localhost:5000")
    print("API Health check: http://localhost:5000/api/health")
    print("Real-time graph learning (REST): http://localhost:5000/api/graph_learning")
    print("Real-time graph learning (WebSocket): Emit 'start_graph_learning' event")
    
    # Check current directory and files
    current_dir = os.path.dirname(os.path.abspath(__file__))
    print(f"Current directory: {current_dir}")
    print(f"Files in directory: {os.listdir(current_dir)}")
    
    # Use socketio.run to start the server with real-time capabilities
    socketio.run(app, debug=True, host='0.0.0.0', port=5000, allow_unsafe_werkzeug=True)


# Activate the virtual environment
# .\venv\Scripts\activate

# Install required packages
# pip install pandas matplotlib cryptography flask flask-cors flask-socketio python-socketio

# Navigate to the PrivacyPreserve directory
# cd PrivacyPreserve

# Run the Flask application
# python app.py