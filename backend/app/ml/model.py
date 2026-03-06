"""GNN Model wrapper for drainage overflow prediction."""
import logging
from typing import Dict, List, Tuple, Optional
from datetime import datetime
import pickle
from pathlib import Path

logger = logging.getLogger(__name__)

# Try to import torch, but gracefully handle if not available
try:
    import torch
    import torch.nn as nn
    from torch_geometric.nn import GCNConv, GATConv
    from torch_geometric.data import Data
    TORCH_AVAILABLE = True
except ImportError:
    logger.warning("PyTorch not available - GNN model will be disabled. Install with: pip install torch torch-geometric")
    TORCH_AVAILABLE = False
    nn = None
    torch = None
    Data = None


class DrainageGNNModel:
    """Graph Neural Network for drainage overflow prediction (PyTorch optional)."""
    
    def __init__(self, input_dim: int, hidden_dim: int = 64, output_dim: int = 1, num_layers: int = 3):
        if not TORCH_AVAILABLE:
            logger.warning("PyTorch not available - using fallback prediction model")
            self.available = False
            return
        
        self.available = True
        self.input_dim = input_dim
        self.hidden_dim = hidden_dim
        self.output_dim = output_dim
        
        self.layers.append(GATConv(hidden_dim * 4, hidden_dim))
        
        # Temporal layers for multi-step forecasting
        self.lstm = nn.LSTM(input_size=hidden_dim, hidden_size=hidden_dim, num_layers=2, batch_first=True)
        
        # Output layer
        self.output_layer = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, output_dim),
            nn.Sigmoid()  # Probability output [0, 1]
        )
    
    def forward(self, data: Data, time_steps: int = 1) -> torch.Tensor:
        """
        Forward pass.
        Args:
            data: PyTorch Geometric Data object
            time_steps: Number of forecast steps (1-24)
        Returns:
            Predicted overflow probabilities
        """
        x, edge_index = data.x, data.edge_index
        
        # Graph convolution layers
        for i, layer in enumerate(self.layers):
            x = layer(x, edge_index)
            if i < len(self.layers) - 1:
                x = torch.relu(x)
        
        # Reshape for LSTM (batch_size * num_nodes, time_steps=1, hidden_dim)
        batch_size = x.shape[0]
        x = x.unsqueeze(1)  # Add time dimension
        
        # LSTM for temporal forecasting
        lstm_out, _ = self.lstm(x)
        x = lstm_out[:, -1, :]  # Take last output
        
        # Output prediction
        predictions = self.output_layer(x)
        
        return predictions.squeeze(-1)


class ModelManager:
    """Manage GNN model lifecycle (train, predict, save, load)."""
    
    def __init__(self, model_path: str = "./models/drainage_gnn_model.pt"):
        self.model_path = Path(model_path)
        self.model_path.parent.mkdir(parents=True, exist_ok=True)
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = None
        self.scaler = None
        self.model_metadata = {}
    
    def create_model(self, input_dim: int, hidden_dim: int = 64) -> DrainageGNNModel:
        """Create new model instance."""
        self.model = DrainageGNNModel(
            input_dim=input_dim,
            hidden_dim=hidden_dim,
            output_dim=1,
            num_layers=3
        ).to(self.device)
        
        logger.info(f"Created GNN model on {self.device}")
        return self.model
    
    def save_model(self, metadata: Dict = None):
        """Save model and metadata."""
        if self.model is None:
            logger.error("No model to save")
            return
        
        try:
            torch.save(self.model.state_dict(), self.model_path)
            
            # Save metadata
            meta_path = self.model_path.with_suffix('.meta')
            if metadata is None:
                metadata = {}
            metadata['timestamp'] = datetime.utcnow().isoformat()
            metadata['device'] = str(self.device)
            
            with open(meta_path, 'wb') as f:
                pickle.dump(metadata, f)
            
            logger.info(f"Model saved to {self.model_path}")
        except Exception as e:
            logger.error(f"Error saving model: {e}")
    
    def load_model(self, input_dim: int) -> DrainageGNNModel:
        """Load pretrained model."""
        if not self.model_path.exists():
            logger.error(f"Model not found at {self.model_path}")
            return None
        
        try:
            self.create_model(input_dim)
            self.model.load_state_dict(torch.load(self.model_path, map_location=self.device))
            self.model.eval()
            
            # Load metadata
            meta_path = self.model_path.with_suffix('.meta')
            if meta_path.exists():
                with open(meta_path, 'rb') as f:
                    self.model_metadata = pickle.load(f)
            
            logger.info(f"Model loaded from {self.model_path}")
            return self.model
        except Exception as e:
            logger.error(f"Error loading model: {e}")
            return None
    
    def predict(self, data: Data, time_steps: int = 1) -> Tuple[torch.Tensor, float]:
        """
        Run inference.
        Returns (predictions, inference_time)
        """
        if self.model is None:
            logger.error("No model loaded")
            return None, 0
        
        import time
        start = time.time()
        
        try:
            with torch.no_grad():
                data = data.to(self.device)
                predictions = self.model(data, time_steps=time_steps)
            
            inference_time = time.time() - start
            logger.debug(f"Inference time: {inference_time:.3f}s")
            
            return predictions.cpu().numpy(), inference_time
        except Exception as e:
            logger.error(f"Error during prediction: {e}")
            return None, 0
    
    def get_model_info(self) -> Dict:
        """Get model information."""
        if self.model is None:
            return {}
        
        return {
            'model_type': 'GAT-GNN',
            'device': str(self.device),
            'metadata': self.model_metadata,
            'total_params': sum(p.numel() for p in self.model.parameters()),
            'trainable_params': sum(p.numel() for p in self.model.parameters() if p.requires_grad)
        }
