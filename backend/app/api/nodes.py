"""API routes for nodes."""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.schemas.schemas import NodeResponse, NodeCreate, NodeUpdate
from app.models.models import Node, NodeType, Edge
from app.data.graph import GraphBuilder

router = APIRouter(prefix="/api/nodes", tags=["nodes"])


@router.get("/", response_model=List[NodeResponse])
async def list_nodes(
    node_type: Optional[str] = None,
    ward: Optional[str] = None,
    at_risk: bool = False,
    db: Session = Depends(get_db)
):
    """
    List drainage nodes with optional filters.
    Query parameters:
    - node_type: Filter by junction, manhole, pumping_station, etc.
    - ward: Filter by ward name
    - at_risk: Only show nodes with recent overflow risks
    """
    query = db.query(Node)
    
    if node_type:
        query = query.filter(Node.node_type == node_type)
    
    if ward:
        query = query.filter(Node.ward == ward)
    
    nodes = query.all()
    
    if at_risk:
        # Filter nodes with historical overflows or recent incidents
        nodes = [n for n in nodes if n.historical_overflow_count > 0]
    
    return nodes


@router.get("/network")
async def get_network_graph(db: Session = Depends(get_db)):
    """Get full node/edge graph for dashboard map rendering."""
    nodes = db.query(Node).all()
    edges = db.query(Edge).all()

    node_payload = [
        {
            "id": n.id,
            "name": n.name,
            "latitude": n.latitude,
            "longitude": n.longitude,
            "node_type": n.node_type.value if hasattr(n.node_type, "value") else str(n.node_type),
        }
        for n in nodes
    ]

    edge_payload = [
        {
            "id": e.id,
            "source_node_id": e.source_node_id,
            "target_node_id": e.target_node_id,
        }
        for e in edges
    ]

    return {
        "nodes": node_payload,
        "edges": edge_payload,
    }


@router.get("/{node_id}", response_model=NodeResponse)
async def get_node(node_id: str, db: Session = Depends(get_db)):
    """Get detailed node information."""
    node = db.query(Node).filter(Node.id == node_id).first()
    
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    
    return node


@router.post("/", response_model=NodeResponse)
async def create_node(
    node_data: NodeCreate,
    db: Session = Depends(get_db)
):
    """Create new node."""
    # Check if already exists
    existing = db.query(Node).filter(Node.id == node_data.id).first()
    if existing:
        raise HTTPException(status_code=409, detail="Node with this ID already exists")
    
    node = Node(**node_data.dict())
    db.add(node)
    db.commit()
    db.refresh(node)
    
    return node


@router.patch("/{node_id}", response_model=NodeResponse)
async def update_node(
    node_id: str,
    update_data: NodeUpdate,
    db: Session = Depends(get_db)
):
    """Update node properties."""
    node = db.query(Node).filter(Node.id == node_id).first()
    
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    
    update_dict = update_data.dict(exclude_unset=True)
    for key, value in update_dict.items():
        setattr(node, key, value)
    
    db.commit()
    db.refresh(node)
    
    return node


@router.get("/{node_id}/connectivity")
async def get_node_connectivity(
    node_id: str,
    db: Session = Depends(get_db)
):
    """Get node connectivity information (neighbors, flow directions)."""
    node = db.query(Node).filter(Node.id == node_id).first()
    
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    
    # Get incoming and outgoing edges
    incoming = db.query(Edge).filter(Edge.target_node_id == node_id).all()
    outgoing = db.query(Edge).filter(Edge.source_node_id == node_id).all()
    
    return {
        'node_id': node_id,
        'incoming_edges': [
            {
                'edge_id': e.id,
                'from_node': e.source_node_id,
                'capacity_lps': e.capacity_lps,
                'length_m': e.length_m
            }
            for e in incoming
        ],
        'outgoing_edges': [
            {
                'edge_id': e.id,
                'to_node': e.target_node_id,
                'capacity_lps': e.capacity_lps,
                'length_m': e.length_m
            }
            for e in outgoing
        ],
        'degree_in': len(incoming),
        'degree_out': len(outgoing),
        'centrality_score': node.centrality_score,
        'is_bottleneck': node.is_bottleneck
    }


@router.get("/{node_id}/maintenance-history")
async def get_maintenance_history(
    node_id: str,
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db)
):
    """Get maintenance and incident history for node."""
    node = db.query(Node).filter(Node.id == node_id).first()
    
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    
    from datetime import timedelta
    from app.models.models import Incident
    
    cutoff = datetime.utcnow() - timedelta(days=days)
    incidents = db.query(Incident).filter(
        Incident.node_id == node_id,
        Incident.incident_start >= cutoff
    ).order_by(Incident.incident_start.desc()).all()
    
    return {
        'node_id': node_id,
        'last_desilting': node.last_desilting_date,
        'days_since_desilting': (datetime.utcnow() - node.last_desilting_date).days if node.last_desilting_date else None,
        'desilting_frequency_days': node.desilting_frequency_days,
        'historical_overflow_count': node.historical_overflow_count,
        'recent_incidents': [
            {
                'incident_id': i.id,
                'type': i.incident_type,
                'severity': i.severity.value,
                'start': i.incident_start,
                'resolved': i.resolved,
                'description': i.description
            }
            for i in incidents
        ]
    }


from datetime import datetime
