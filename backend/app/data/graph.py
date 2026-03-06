"""Graph construction and analysis for drainage network."""
import logging
from typing import Dict, List, Tuple
import networkx as nx
from sqlalchemy.orm import Session
from app.models.models import Node, Edge

logger = logging.getLogger(__name__)


class GraphBuilder:
    """Build and analyze drainage network graph."""
    
    @staticmethod
    def build_networkx_graph(db: Session) -> nx.DiGraph:
        """
        Build NetworkX directed graph from database.
        Returns networkx DiGraph.
        """
        G = nx.DiGraph()
        
        # Add nodes with attributes
        nodes = db.query(Node).all()
        for node in nodes:
            G.add_node(
                node.id,
                node_type=node.node_type.value,
                latitude=node.latitude,
                longitude=node.longitude,
                capacity=node.capacity_lps,
                depth=node.depth_m,
                diameter=node.diameter_mm,
                overflow_count=node.historical_overflow_count
            )
        
        # Add edges with attributes
        edges = db.query(Edge).all()
        for edge in edges:
            G.add_edge(
                edge.source_node_id,
                edge.target_node_id,
                length=edge.length_m,
                capacity=edge.capacity_lps,
                diameter=edge.diameter_mm,
                avg_flow=edge.avg_flow_lps,
                material=edge.material,
                id=edge.id
            )
        
        logger.info(f"Built graph with {G.number_of_nodes()} nodes and {G.number_of_edges()} edges")
        return G
    
    @staticmethod
    def calculate_node_properties(db: Session, G: nx.DiGraph):
        """Calculate and update node centrality and degree metrics."""
        
        # In-degree and out-degree
        in_degree = dict(G.in_degree())
        out_degree = dict(G.out_degree())
        
        # Betweenness centrality (identifies bottlenecks)
        betweenness = nx.betweenness_centrality(G, weight='length')
        
        # Update database
        for node_id, centrality in betweenness.items():
            node = db.query(Node).filter(Node.id == node_id).first()
            if node:
                node.degree_in = in_degree.get(node_id, 0)
                node.degree_out = out_degree.get(node_id, 0)
                node.centrality_score = centrality
                
                # Mark as bottleneck if centrality > threshold (0.3)
                node.is_bottleneck = centrality > 0.3
        
        db.commit()
        logger.info("Updated node properties")
    
    @staticmethod
    def get_downstream_nodes(db: Session, G: nx.DiGraph, node_id: str, max_distance: int = 5) -> List[str]:
        """Get all nodes downstream of the given node."""
        try:
            downstream = []
            visited = set()
            queue = [(node_id, 0)]
            
            while queue:
                current_id, distance = queue.pop(0)
                if current_id in visited or distance > max_distance:
                    continue
                
                visited.add(current_id)
                if current_id != node_id:
                    downstream.append(current_id)
                
                # Add successors to queue
                for successor in G.successors(current_id):
                    if successor not in visited:
                        queue.append((successor, distance + 1))
            
            return downstream
        except Exception as e:
            logger.error(f"Error getting downstream nodes for {node_id}: {e}")
            return []
    
    @staticmethod
    def identify_critical_paths(db: Session, G: nx.DiGraph) -> Dict[str, float]:
        """
        Identify critical paths (flow bottlenecks) in drainage network.
        Returns {node_id: criticality_score}
        """
        critical_paths = {}
        
        # Find all nodes with outfall (end points)
        outfalls = db.query(Node).filter(Node.node_type == 'outfall').all()
        
        for outfall in outfalls:
            # Find all paths leading to this outfall
            try:
                for node in G.nodes():
                    if node == outfall.id:
                        continue
                    
                    try:
                        paths = list(nx.all_simple_paths(G, node, outfall.id, cutoff=10))
                        if paths:
                            # Criticality based on number of paths (fewer = more critical)
                            criticality = 1.0 / (1.0 + len(paths))
                            critical_paths[node] = critical_paths.get(node, 0) + criticality
                    except nx.NetworkXNoPath:
                        pass
            except Exception as e:
                logger.warning(f"Error analyzing paths to {outfall.id}: {e}")
        
        return critical_paths
    
    @staticmethod
    def get_connectivity_stats(G: nx.DiGraph) -> Dict:
        """Get graph connectivity statistics."""
        stats = {
            'total_nodes': G.number_of_nodes(),
            'total_edges': G.number_of_edges(),
            'is_connected': nx.is_strongly_connected(G),
            'weakly_connected_components': nx.number_weakly_connected_components(G),
            'avg_degree': sum(dict(G.degree()).values()) / G.number_of_nodes() if G.number_of_nodes() > 0 else 0,
        }
        return stats
