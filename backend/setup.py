"""Backend setup and configuration utilities."""
import logging
import uuid
import argparse
import os
from sqlalchemy.orm import Session
from app.core.database import SessionLocal, init_db
from app.core.security import hash_password
from app.models.models import Node, Edge, User
from app.data.graph import GraphBuilder
import json

logger = logging.getLogger(__name__)


def load_sample_data():
    """Load sample drainage network data for testing."""
    db = SessionLocal()
    
    try:
        # Sample nodes (Sellur area, Madurai)
        sample_nodes = [
            {
                'id': 'node_001',
                'node_type': 'junction',
                'name': 'Sellur Main Junction',
                'ward': 'Sellur',
                'street': 'Main Road',
                'latitude': 9.94,
                'longitude': 77.73,
                'diameter_mm': 600,
                'depth_m': 2.0,
                'capacity_lps': 150,
                'age_years': 3
            },
            {
                'id': 'node_002',
                'node_type': 'manhole',
                'name': 'Sellur Secondary',
                'ward': 'Sellur',
                'latitude': 9.945,
                'longitude': 77.735,
                'diameter_mm': 400,
                'depth_m': 1.5,
                'capacity_lps': 80,
                'age_years': 5
            },
            {
                'id': 'node_003',
                'node_type': 'pumping_station',
                'name': 'Sellur Pump Station',
                'ward': 'Sellur',
                'latitude': 9.950,
                'longitude': 77.740,
                'capacity_lps': 200,
                'age_years': 2
            }
        ]
        
        # Sample edges
        sample_edges = [
            {
                'id': 'edge_001',
                'source_node_id': 'node_001',
                'target_node_id': 'node_002',
                'length_m': 500,
                'diameter_mm': 400,
                'capacity_lps': 80,
                'slope_percent': 0.5
            },
            {
                'id': 'edge_002',
                'source_node_id': 'node_002',
                'target_node_id': 'node_003',
                'length_m': 800,
                'diameter_mm': 500,
                'capacity_lps': 150,
                'slope_percent': 0.3
            }
        ]
        
        # Ingest data
        from app.data.ingester import DataIngester
        
        ingester = DataIngester()
        nodes_created, errors = ingester.ingest_nodes(db, sample_nodes)
        edges_created, errors = ingester.ingest_edges(db, sample_edges)
        
        logger.info(f"Loaded sample data: {nodes_created} nodes, {edges_created} edges")
        return True
    
    except Exception as e:
        logger.error(f"Error loading sample data: {e}")
        return False
    finally:
        db.close()


def setup_graph_metrics():
    """Calculate and store graph metrics."""
    db = SessionLocal()
    
    try:
        graph_builder = GraphBuilder()
        G = graph_builder.build_networkx_graph(db)
        
        logger.info("Calculating node properties...")
        graph_builder.calculate_node_properties(db, G)
        
        stats = graph_builder.get_connectivity_stats(G)
        logger.info(f"Graph stats: {stats}")
        
        return stats
    
    except Exception as e:
        logger.error(f"Error setting up graph metrics: {e}")
        return None
    finally:
        db.close()


def create_default_admin():
    """Create default admin user if not exists."""
    db = SessionLocal()
    
    try:
        # Check if admin user already exists
        existing_admin = db.query(User).filter(User.username == "admin").first()
        if existing_admin:
            logger.info("Admin user already exists")
            return
        
        # Create new admin user with argon2 hashing
        admin_user = User(
            id=str(uuid.uuid4()),
            email="admin@vaigai-sense.local",
            username="admin",
            hashed_password=hash_password("admin123"),
            full_name="System Administrator",
            roles=["admin"],
            is_active=True
        )
        
        db.add(admin_user)
        db.commit()
        logger.info("✅ Default admin user created: admin / admin123")
        
    except Exception as e:
        logger.error(f"Error creating admin user: {e}")
        import traceback
        traceback.print_exc()
        db.rollback()
    finally:
        db.close()


def load_dataset_collection(base_path: str):
    """Load external dataset collection by auto-discovering node and edge CSV files."""
    from app.data.ingester import DataIngester

    dataset_root = os.path.abspath(base_path)
    if not os.path.exists(dataset_root):
        raise FileNotFoundError(f"Dataset path not found: {dataset_root}")

    files = DataIngester.discover_dataset_files(dataset_root)
    if not files:
        raise RuntimeError(
            f"No compatible CSV files discovered under: {dataset_root}"
        )

    db = SessionLocal()
    try:
        ingester = DataIngester()
        nodes_created = 0
        edges_created = 0
        incidents_created = 0
        desilting_updated = 0
        weather_created = 0
        errors: list[str] = []

        if "nodes_csv" in files:
            nodes_data = ingester.load_nodes_from_csv(files["nodes_csv"])
            nodes_created, node_errors = ingester.ingest_nodes(db, nodes_data)
            errors.extend(node_errors)
            logger.info(
                f"Nodes import done. source={files['nodes_csv']} created={nodes_created}"
            )
        elif "nodes_geojson" in files:
            nodes_data = ingester.load_nodes_from_geojson(files["nodes_geojson"])
            nodes_created, node_errors = ingester.ingest_nodes(db, nodes_data)
            errors.extend(node_errors)
            logger.info(
                f"Nodes import done. source={files['nodes_geojson']} created={nodes_created}"
            )
        else:
            logger.warning("No node CSV discovered; skipping node import.")

        if "edges_csv" in files:
            edges_data = ingester.load_edges_from_csv(files["edges_csv"])
            edges_created, edge_errors = ingester.ingest_edges(db, edges_data)
            errors.extend(edge_errors)
            logger.info(
                f"Edges import done. source={files['edges_csv']} created={edges_created}"
            )
        else:
            logger.warning("No edge CSV discovered; skipping edge import.")

        if "overflow_incidents_csv" in files:
            incidents_data = ingester.load_overflow_incidents_from_csv(
                files["overflow_incidents_csv"]
            )
            incidents_created, incident_errors = ingester.ingest_incidents(
                db, incidents_data
            )
            errors.extend(incident_errors)
            logger.info(
                f"Incidents import done. source={files['overflow_incidents_csv']} created={incidents_created}"
            )
        else:
            logger.warning("No overflow incidents CSV discovered; skipping incident import.")

        if "desilting_logs_csv" in files:
            desilting_data = ingester.load_desilting_logs_from_csv(files["desilting_logs_csv"])
            desilting_updated, desilting_errors = ingester.apply_desilting_logs(
                db, desilting_data
            )
            errors.extend(desilting_errors)
            logger.info(
                f"Desilting updates done. source={files['desilting_logs_csv']} updated_nodes={desilting_updated}"
            )
        else:
            logger.warning("No desilting CSV discovered; skipping desilting updates.")

        if "weather_monsoon_csv" in files:
            weather_data = ingester.load_monsoon_patterns_from_csv(files["weather_monsoon_csv"])
            weather_created, weather_errors = ingester.ingest_weather_data(db, weather_data)
            errors.extend(weather_errors)
            logger.info(
                f"Weather import done. source={files['weather_monsoon_csv']} created={weather_created}"
            )
        else:
            logger.warning("No weather CSV discovered; skipping weather import.")

        logger.info(
            "Dataset import summary: "
            f"nodes_created={nodes_created}, edges_created={edges_created}, "
            f"incidents_created={incidents_created}, desilting_updated={desilting_updated}, "
            f"weather_created={weather_created}, errors={len(errors)}"
        )
        return {
            "dataset_root": dataset_root,
            "files": files,
            "nodes_created": nodes_created,
            "edges_created": edges_created,
            "incidents_created": incidents_created,
            "desilting_updated": desilting_updated,
            "weather_created": weather_created,
            "errors": errors[:20],
        }
    finally:
        db.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser(description="Vaigai-Sense backend bootstrap")
    parser.add_argument(
        "--dataset-path",
        type=str,
        default=os.getenv("MADURAI_DATASET_PATH"),
        help="Path to downloaded dataset root (auto-discovers node/edge CSV files)",
    )
    args = parser.parse_args()
    
    print("Initializing Vaigai-Sense backend...")
    print("1. Creating database tables...")
    init_db()
    
    print("2. Creating default admin user...")
    create_default_admin()
    
    print("3. Loading sample data (optional)...")
    try:
        load_sample_data()
    except Exception as e:
        print(f"   ⚠️  Sample data loading skipped: {str(e)[:100]}")
    
    print("4. Computing graph metrics (optional)...")
    try:
        setup_graph_metrics()
    except Exception as e:
        print(f"   Warning: Graph metrics skipped: {str(e)[:100]}")

    if args.dataset_path:
        print("5. Loading external dataset...")
        try:
            result = load_dataset_collection(args.dataset_path)
            print(
                "   Imported "
                f"nodes={result['nodes_created']}, "
                f"edges={result['edges_created']}, "
                f"incidents={result['incidents_created']}, "
                f"weather={result['weather_created']}, "
                f"desilting_updates={result['desilting_updated']}"
            )
            print(f"   Discovered files: {result['files']}")
            if result["errors"]:
                print(f"   Non-fatal import issues: {len(result['errors'])} (showing up to 20)")
                for err in result["errors"]:
                    print(f"   - {err}")
        except Exception as e:
            print(f"   Warning: Dataset load skipped: {str(e)[:200]}")
    
    print("Backend setup complete! Database ready.")
    print("   Admin user: admin / admin123")
