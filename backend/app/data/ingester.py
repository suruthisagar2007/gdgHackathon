"""Data pipeline for ingesting and validating drainage network data."""
import logging
from typing import List, Dict, Tuple
import json
import csv
import os
from glob import glob
from datetime import datetime, timedelta
import uuid
import math
from sqlalchemy.orm import Session
from app.models.models import Node, Edge, NodeType, Incident, WeatherData, AlertSeverity
from app.core.config import settings

logger = logging.getLogger(__name__)

try:
    import geopandas as gpd
except ImportError:  # Optional dependency for shapefile workflows
    gpd = None


class GraphValidator:
    """Validate drainage network graph connectivity and consistency."""
    
    @staticmethod
    def validate_connectivity(nodes: Dict, edges: List[Dict]) -> Tuple[bool, List[str]]:
        """
        Check graph connectivity.
        Returns (is_valid, error_messages)
        """
        errors = []
        
        # Check if all edges reference existing nodes
        node_ids = set(nodes.keys())
        for edge in edges:
            if edge['source_node_id'] not in node_ids:
                errors.append(f"Edge {edge['id']}: Source node {edge['source_node_id']} not found")
            if edge['target_node_id'] not in node_ids:
                errors.append(f"Edge {edge['id']}: Target node {edge['target_node_id']} not found")
        
        # Check for duplicate edges
        edge_pairs = set()
        for edge in edges:
            pair = (edge['source_node_id'], edge['target_node_id'])
            if pair in edge_pairs:
                errors.append(f"Duplicate edge: {edge['source_node_id']} -> {edge['target_node_id']}")
            edge_pairs.add(pair)
        
        return len(errors) == 0, errors
    
    @staticmethod
    def validate_geospatial(nodes: Dict) -> Tuple[bool, List[str]]:
        """
        Validate geospatial boundaries.
        Returns (is_valid, error_messages)
        """
        errors = []
        bounds = settings.CITY_BOUNDS
        
        for node_id, node in nodes.items():
            lat = node.get('latitude')
            lon = node.get('longitude')
            
            if lat is None or lon is None:
                errors.append(f"Node {node_id}: Missing latitude/longitude")
                continue
            
            if not (bounds['lat_min'] <= lat <= bounds['lat_max']):
                errors.append(f"Node {node_id}: Latitude {lat} out of bounds")
            
            if not (bounds['lon_min'] <= lon <= bounds['lon_max']):
                errors.append(f"Node {node_id}: Longitude {lon} out of bounds")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def validate_data_quality(nodes: Dict) -> Tuple[float, List[str]]:
        """
        Calculate data quality coverage and identify missing fields.
        Returns (coverage_percent, missing_fields_list)
        """
        if not nodes:
            return 0.0, []
        
        critical_fields = ['id', 'node_type', 'latitude', 'longitude']
        optional_fields = ['diameter_mm', 'depth_m', 'capacity_lps', 'age_years']
        
        issues = []
        total_coverage = 0
        
        for node_id, node in nodes.items():
            missing = [f for f in critical_fields if f not in node or node[f] is None]
            if missing:
                issues.append(f"Node {node_id}: Missing {missing}")
            
            # Calculate coverage for this node
            present_fields = sum(1 for f in optional_fields if f in node and node[f] is not None)
            total_coverage += present_fields / len(optional_fields)
        
        coverage = (total_coverage / len(nodes)) * 100 if nodes else 0
        return coverage, issues


class DataIngester:
    """Ingest drainage network data from GIS shapefiles or GeoJSON."""

    @staticmethod
    def _find_first_matching_file(base_path: str, patterns: List[str]) -> str | None:
        """Find first file that matches any glob pattern."""
        for pattern in patterns:
            matches = glob(os.path.join(base_path, "**", pattern), recursive=True)
            if matches:
                return sorted(matches)[0]
        return None

    @staticmethod
    def discover_dataset_files(base_path: str) -> Dict[str, str]:
        """
        Discover likely node/edge CSV files inside the dataset directory.
        Returns keys: nodes_csv, edges_csv if discovered.
        """
        files: Dict[str, str] = {}

        nodes_csv = DataIngester._find_first_matching_file(
            base_path,
            [
                "*node*.csv",
                "*nodes*.csv",
                "*drainage*node*.csv",
                "*junction*.csv",
            ],
        )
        edges_csv = DataIngester._find_first_matching_file(
            base_path,
            [
                "*edge*.csv",
                "*pipe*.csv",
                "*network*.csv",
                "*drainage*network*.csv",
            ],
        )

        if nodes_csv:
            files["nodes_csv"] = nodes_csv
        else:
            nodes_geojson = DataIngester._find_first_matching_file(
                base_path,
                [
                    "*node*.geojson",
                    "*nodes*.geojson",
                    "*drainage_nodes.geojson",
                ],
            )
            if nodes_geojson:
                files["nodes_geojson"] = nodes_geojson
        if edges_csv:
            files["edges_csv"] = edges_csv

        overflow_incidents_csv = DataIngester._find_first_matching_file(
            base_path,
            [
                "overflow_incidents.csv",
                "*incident*.csv",
            ],
        )
        if overflow_incidents_csv:
            files["overflow_incidents_csv"] = overflow_incidents_csv

        desilting_logs_csv = DataIngester._find_first_matching_file(
            base_path,
            [
                "desilting_logs.csv",
                "*desilting*.csv",
            ],
        )
        if desilting_logs_csv:
            files["desilting_logs_csv"] = desilting_logs_csv

        weather_monsoon_csv = DataIngester._find_first_matching_file(
            base_path,
            [
                "monsoon_patterns.csv",
                "*monsoon*.csv",
                "*weather*.csv",
            ],
        )
        if weather_monsoon_csv:
            files["weather_monsoon_csv"] = weather_monsoon_csv

        return files

    @staticmethod
    def _pick(row: Dict, keys: List[str], default=None):
        """Pick first available key from row dict."""
        for key in keys:
            if key in row and row[key] not in ("", None):
                return row[key]
        return default

    @staticmethod
    def _to_float(value):
        if value in ("", None):
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _to_int(value):
        if value in ("", None):
            return None
        try:
            return int(float(value))
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _to_datetime(value):
        if value in ("", None):
            return None
        text = str(value).strip()
        formats = [
            "%Y-%m-%d",
            "%Y-%m-%d %H:%M:%S",
            "%Y/%m/%d",
            "%d-%m-%Y",
        ]
        for fmt in formats:
            try:
                return datetime.strptime(text, fmt)
            except ValueError:
                continue
        return None

    @staticmethod
    def _normalize_node_type(raw: str) -> NodeType:
        """Map free-text node type into NodeType enum."""
        value = (raw or "").strip().lower().replace(" ", "_")
        if value in {t.value for t in NodeType}:
            return NodeType(value)
        if "manhole" in value:
            return NodeType.MANHOLE
        if "pump" in value:
            return NodeType.PUMPING_STATION
        if "outfall" in value:
            return NodeType.OUTFALL
        if "treatment" in value:
            return NodeType.TREATMENT_PLANT
        return NodeType.JUNCTION

    @staticmethod
    def load_nodes_from_csv(filepath: str) -> List[Dict]:
        """Load and normalize node records from CSV."""
        records: List[Dict] = []
        with open(filepath, "r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                node_id = DataIngester._pick(row, ["id", "node_id", "nodeid", "node"])
                lat = DataIngester._to_float(
                    DataIngester._pick(row, ["latitude", "lat", "y"])
                )
                lon = DataIngester._to_float(
                    DataIngester._pick(row, ["longitude", "lon", "lng", "x"])
                )
                if not node_id or lat is None or lon is None:
                    continue

                records.append(
                    {
                        "id": str(node_id),
                        "node_type": DataIngester._normalize_node_type(
                            str(
                                DataIngester._pick(
                                    row, ["node_type", "type", "category"], "junction"
                                )
                            )
                        ),
                        "name": DataIngester._pick(row, ["name", "node_name"]),
                        "ward": DataIngester._pick(row, ["ward", "zone", "area"]),
                        "street": DataIngester._pick(row, ["street", "road"]),
                        "latitude": lat,
                        "longitude": lon,
                        "diameter_mm": DataIngester._to_float(
                            DataIngester._pick(row, ["diameter_mm", "diameter"])
                        ),
                        "depth_m": DataIngester._to_float(
                            DataIngester._pick(row, ["depth_m", "depth"])
                        ),
                        "capacity_lps": DataIngester._to_float(
                            DataIngester._pick(row, ["capacity_lps", "capacity"])
                        ),
                        "age_years": DataIngester._to_int(
                            DataIngester._pick(row, ["age_years", "age"])
                        ),
                    }
                )
        logger.info(f"Loaded {len(records)} node records from CSV: {filepath}")
        return records

    @staticmethod
    def load_nodes_from_geojson(filepath: str) -> List[Dict]:
        """Load and normalize node records from GeoJSON."""
        records: List[Dict] = []
        geojson = DataIngester.load_geojson(filepath)
        features = geojson.get("features", [])

        for feature in features:
            props = feature.get("properties", {}) or {}
            geometry = feature.get("geometry", {}) or {}
            coords = geometry.get("coordinates", [])
            if not isinstance(coords, list) or len(coords) < 2:
                continue

            lon = DataIngester._to_float(coords[0])
            lat = DataIngester._to_float(coords[1])
            node_id = DataIngester._pick(props, ["node_id", "id", "nodeid", "node"])
            if not node_id or lat is None or lon is None:
                continue

            year_installed = DataIngester._to_int(
                DataIngester._pick(props, ["year_installed", "year_laid"])
            )
            age_years = (
                max(datetime.utcnow().year - year_installed, 0)
                if year_installed is not None
                else None
            )

            records.append(
                {
                    "id": str(node_id),
                    "node_type": DataIngester._normalize_node_type(
                        str(DataIngester._pick(props, ["node_type", "type"], "junction"))
                    ),
                    "name": DataIngester._pick(props, ["name", "node_name"]),
                    "ward": DataIngester._pick(props, ["ward", "zone", "area"]),
                    "street": DataIngester._pick(props, ["street", "road"]),
                    "latitude": lat,
                    "longitude": lon,
                    "diameter_mm": DataIngester._to_float(
                        DataIngester._pick(props, ["diameter_mm", "diameter"])
                    ),
                    "depth_m": DataIngester._to_float(
                        DataIngester._pick(props, ["depth_m", "depth"])
                    ),
                    "capacity_lps": DataIngester._to_float(
                        DataIngester._pick(props, ["capacity_lps", "capacity"])
                    ),
                    "age_years": age_years,
                    "metadata": {
                        "material": DataIngester._pick(props, ["material"]),
                        "year_installed": year_installed,
                        "last_desilted_year": DataIngester._to_int(
                            DataIngester._pick(props, ["last_desilted"])
                        ),
                        "connectivity": DataIngester._to_int(
                            DataIngester._pick(props, ["connectivity"])
                        ),
                    },
                }
            )

        logger.info(f"Loaded {len(records)} node records from GeoJSON: {filepath}")
        return records

    @staticmethod
    def load_edges_from_csv(filepath: str) -> List[Dict]:
        """Load and normalize edge records from CSV."""
        records: List[Dict] = []
        with open(filepath, "r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for idx, row in enumerate(reader, start=1):
                source = DataIngester._pick(
                    row, ["source_node_id", "source", "from_node", "from"]
                )
                target = DataIngester._pick(
                    row, ["target_node_id", "target", "to_node", "to"]
                )
                edge_id = DataIngester._pick(row, ["id", "edge_id", "pipe_id"]) or f"edge_{idx:05d}"
                if not source or not target:
                    continue

                capacity_lps = DataIngester._to_float(
                    DataIngester._pick(row, ["capacity_lps", "capacity"])
                )
                capacity_cumec = DataIngester._to_float(
                    DataIngester._pick(row, ["capacity_cumec"])
                )
                if capacity_lps is None and capacity_cumec is not None:
                    capacity_lps = capacity_cumec * 1000.0

                records.append(
                    {
                        "id": str(edge_id),
                        "source_node_id": str(source),
                        "target_node_id": str(target),
                        "length_m": DataIngester._to_float(
                            DataIngester._pick(row, ["length_m", "length"])
                        ),
                        "diameter_mm": DataIngester._to_float(
                            DataIngester._pick(row, ["diameter_mm", "diameter"])
                        ),
                        "slope_percent": DataIngester._to_float(
                            DataIngester._pick(row, ["slope_percent", "slope"])
                        ),
                        "capacity_lps": capacity_lps,
                        "age_years": DataIngester._to_int(
                            DataIngester._pick(row, ["age_years", "age"])
                        ),
                        "avg_flow_lps": DataIngester._to_float(
                            DataIngester._pick(row, ["avg_flow_lps", "avg_flow"])
                        ),
                        "peak_flow_lps": DataIngester._to_float(
                            DataIngester._pick(row, ["peak_flow_lps", "peak_flow"])
                        ),
                        "flow_direction": DataIngester._pick(
                            row, ["flow_direction", "direction"], "forward"
                        ),
                    }
                )
        logger.info(f"Loaded {len(records)} edge records from CSV: {filepath}")
        return records

    @staticmethod
    def load_overflow_incidents_from_csv(filepath: str) -> List[Dict]:
        """Load and normalize overflow incidents from CSV."""
        records: List[Dict] = []
        with open(filepath, "r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                incident_id = DataIngester._pick(row, ["incident_id", "id"])
                ts = DataIngester._to_datetime(DataIngester._pick(row, ["timestamp", "date"]))
                severity_raw = str(DataIngester._pick(row, ["severity"], "low")).strip().lower()
                if severity_raw not in {"low", "medium", "high", "critical"}:
                    severity_raw = "low"

                coords_text = DataIngester._pick(row, ["location_coordinates", "coordinates"], "")
                lat = None
                lon = None
                if isinstance(coords_text, str) and "," in coords_text:
                    parts = [p.strip() for p in coords_text.split(",")]
                    if len(parts) >= 2:
                        lat = DataIngester._to_float(parts[0])
                        lon = DataIngester._to_float(parts[1])

                if not incident_id or ts is None:
                    continue

                records.append(
                    {
                        "id": str(incident_id),
                        "incident_start": ts,
                        "severity": severity_raw,
                        "incident_type": "overflow",
                        "ward": DataIngester._pick(row, ["location_ward", "ward"]),
                        "lat": lat,
                        "lon": lon,
                        "duration_minutes": DataIngester._to_int(
                            DataIngester._pick(row, ["duration_minutes"])
                        ),
                        "description": f"Cause: {DataIngester._pick(row, ['cause'], 'unknown')}",
                        "estimated_volume_liters": DataIngester._to_float(
                            DataIngester._pick(row, ["peak_water_depth_m"])
                        ),
                        "resolved": str(DataIngester._pick(row, ["status"], "")).strip().lower()
                        == "resolved",
                        "data_source": "overflow_incidents_csv",
                    }
                )
        logger.info(f"Loaded {len(records)} overflow incidents from CSV: {filepath}")
        return records

    @staticmethod
    def load_desilting_logs_from_csv(filepath: str) -> List[Dict]:
        """Load and normalize desilting logs from CSV."""
        records: List[Dict] = []
        with open(filepath, "r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                node_id = DataIngester._pick(row, ["node_id", "node"])
                desilt_date = DataIngester._to_datetime(DataIngester._pick(row, ["date"]))
                if not node_id or desilt_date is None:
                    continue
                records.append(
                    {
                        "node_id": str(node_id),
                        "date": desilt_date,
                    }
                )
        logger.info(f"Loaded {len(records)} desilting logs from CSV: {filepath}")
        return records

    @staticmethod
    def load_monsoon_patterns_from_csv(filepath: str) -> List[Dict]:
        """Load and normalize monsoon pattern records from CSV."""
        records: List[Dict] = []
        with open(filepath, "r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                year = DataIngester._to_int(DataIngester._pick(row, ["year"]))
                month = DataIngester._to_int(DataIngester._pick(row, ["month"]))
                if year is None or month is None:
                    continue
                observation_time = datetime(year, month, 1)
                records.append(
                    {
                        "observation_time": observation_time,
                        "rainfall_mm": DataIngester._to_float(
                            DataIngester._pick(row, ["avg_daily_rainfall_mm", "rainfall_mm"])
                        ),
                        "rainfall_cumulative_24h_mm": DataIngester._to_float(
                            DataIngester._pick(row, ["total_monthly_rainfall_mm"])
                        ),
                        "humidity_percent": DataIngester._to_float(
                            DataIngester._pick(row, ["humidity_percent"])
                        ),
                        "temperature_celsius": None,
                        "weather_alert": "monsoon" if month in (6, 7, 8, 9, 10, 11) else None,
                    }
                )
        logger.info(f"Loaded {len(records)} weather records from CSV: {filepath}")
        return records

    @staticmethod
    def _nearest_node_id(db: Session, lat: float, lon: float) -> str | None:
        """Find nearest node by simple Euclidean distance in lat/lon space."""
        if lat is None or lon is None:
            return None
        nodes = db.query(Node.id, Node.latitude, Node.longitude).all()
        if not nodes:
            return None
        best_node_id = None
        best_distance = float("inf")
        for node in nodes:
            d = math.sqrt((node.latitude - lat) ** 2 + (node.longitude - lon) ** 2)
            if d < best_distance:
                best_distance = d
                best_node_id = node.id
        return best_node_id
    
    @staticmethod
    def load_geojson(filepath: str) -> Dict:
        """Load GeoJSON file."""
        try:
            with open(filepath, 'r') as f:
                geojson = json.load(f)
            logger.info(f"Loaded GeoJSON: {filepath}")
            return geojson
        except Exception as e:
            logger.error(f"Failed to load GeoJSON: {e}")
            raise
    
    @staticmethod
    def load_shapefile(filepath: str):
        """Load shapefile as GeoDataFrame."""
        if gpd is None:
            raise ImportError("geopandas is required to read shapefiles. Install geopandas first.")
        try:
            gdf = gpd.read_file(filepath)
            logger.info(f"Loaded shapefile: {filepath} ({len(gdf)} features)")
            return gdf
        except Exception as e:
            logger.error(f"Failed to load shapefile: {e}")
            raise
    
    @staticmethod
    def ingest_nodes(db: Session, nodes_data: List[Dict]) -> Tuple[int, List[str]]:
        """
        Ingest node data into database.
        Returns (count_created, errors)
        """
        errors = []
        created_count = 0
        
        for node_data in nodes_data:
            try:
                # Validate required fields
                required = ['id', 'node_type', 'latitude', 'longitude']
                if not all(k in node_data for k in required):
                    errors.append(f"Node missing required fields: {node_data}")
                    continue
                
                if db.query(Node).filter(Node.id == node_data["id"]).first():
                    continue

                # Create node object
                node = Node(
                    id=node_data['id'],
                    node_type=node_data['node_type'],
                    name=node_data.get('name'),
                    ward=node_data.get('ward'),
                    street=node_data.get('street'),
                    latitude=float(node_data['latitude']),
                    longitude=float(node_data['longitude']),
                    diameter_mm=node_data.get('diameter_mm'),
                    depth_m=node_data.get('depth_m'),
                    capacity_lps=node_data.get('capacity_lps'),
                    age_years=node_data.get('age_years'),
                    extra_data=node_data.get('metadata')
                )
                
                db.add(node)
                created_count += 1
            except Exception as e:
                errors.append(f"Error ingesting node {node_data.get('id')}: {str(e)}")
        
        try:
            db.commit()
            logger.info(f"Ingested {created_count} nodes")
        except Exception as e:
            db.rollback()
            errors.append(f"Database commit failed: {str(e)}")
        
        return created_count, errors
    
    @staticmethod
    def ingest_edges(db: Session, edges_data: List[Dict]) -> Tuple[int, List[str]]:
        """
        Ingest edge data into database.
        Returns (count_created, errors)
        """
        errors = []
        created_count = 0
        
        for edge_data in edges_data:
            try:
                required = ['id', 'source_node_id', 'target_node_id']
                if not all(k in edge_data for k in required):
                    errors.append(f"Edge missing required fields: {edge_data}")
                    continue
                
                if db.query(Edge).filter(Edge.id == edge_data["id"]).first():
                    continue

                edge = Edge(
                    id=edge_data['id'],
                    source_node_id=edge_data['source_node_id'],
                    target_node_id=edge_data['target_node_id'],
                    length_m=edge_data.get('length_m'),
                    diameter_mm=edge_data.get('diameter_mm'),
                    slope_percent=edge_data.get('slope_percent'),
                    capacity_lps=edge_data.get('capacity_lps'),
                    age_years=edge_data.get('age_years'),
                    avg_flow_lps=edge_data.get('avg_flow_lps'),
                    peak_flow_lps=edge_data.get('peak_flow_lps'),
                    flow_direction=edge_data.get('flow_direction', 'forward'),
                )
                
                db.add(edge)
                created_count += 1
            except Exception as e:
                errors.append(f"Error ingesting edge {edge_data.get('id')}: {str(e)}")
        
        try:
            db.commit()
            logger.info(f"Ingested {created_count} edges")
        except Exception as e:
            db.rollback()
            errors.append(f"Database commit failed: {str(e)}")
        
        return created_count, errors

    @staticmethod
    def ingest_incidents(db: Session, incidents_data: List[Dict]) -> Tuple[int, List[str]]:
        """Ingest incident records into database."""
        errors = []
        created_count = 0

        for incident_data in incidents_data:
            try:
                if db.query(Incident).filter(Incident.id == incident_data["id"]).first():
                    continue

                node_id = DataIngester._nearest_node_id(
                    db, incident_data.get("lat"), incident_data.get("lon")
                )
                if not node_id:
                    errors.append(f"Incident {incident_data['id']}: Unable to map to node")
                    continue

                severity = AlertSeverity(incident_data["severity"])
                start_time = incident_data["incident_start"]
                duration = incident_data.get("duration_minutes")
                end_time = (
                    start_time + timedelta(minutes=duration)
                    if duration is not None and duration > 0
                    else None
                )

                incident = Incident(
                    id=incident_data["id"],
                    node_id=node_id,
                    incident_type=incident_data.get("incident_type", "overflow"),
                    severity=severity,
                    incident_start=start_time,
                    incident_end=end_time,
                    description=incident_data.get("description"),
                    area_affected=incident_data.get("ward"),
                    estimated_volume_liters=incident_data.get("estimated_volume_liters"),
                    was_predicted=False,
                    resolved=incident_data.get("resolved", False),
                    data_source=incident_data.get("data_source", "dataset"),
                )
                db.add(incident)
                created_count += 1
            except Exception as e:
                errors.append(
                    f"Error ingesting incident {incident_data.get('id')}: {str(e)}"
                )

        try:
            db.commit()
            logger.info(f"Ingested {created_count} incidents")
        except Exception as e:
            db.rollback()
            errors.append(f"Database commit failed (incidents): {str(e)}")

        return created_count, errors

    @staticmethod
    def apply_desilting_logs(db: Session, desilting_logs: List[Dict]) -> Tuple[int, List[str]]:
        """Update node desilting metadata from desilting logs."""
        errors = []
        updated_count = 0
        latest_by_node: Dict[str, datetime] = {}

        for row in desilting_logs:
            node_id = row["node_id"]
            date_value = row["date"]
            if node_id not in latest_by_node or date_value > latest_by_node[node_id]:
                latest_by_node[node_id] = date_value

        for node_id, latest_date in latest_by_node.items():
            node = db.query(Node).filter(Node.id == node_id).first()
            if not node:
                errors.append(f"Desilting log: node not found {node_id}")
                continue
            if node.last_desilting_date is None or latest_date > node.last_desilting_date:
                node.last_desilting_date = latest_date
                updated_count += 1

        try:
            db.commit()
            logger.info(f"Updated desilting dates for {updated_count} nodes")
        except Exception as e:
            db.rollback()
            errors.append(f"Database commit failed (desilting): {str(e)}")

        return updated_count, errors

    @staticmethod
    def ingest_weather_data(db: Session, weather_data: List[Dict]) -> Tuple[int, List[str]]:
        """Ingest weather records into weather_data table."""
        errors = []
        created_count = 0
        lat_center = (settings.CITY_BOUNDS["lat_min"] + settings.CITY_BOUNDS["lat_max"]) / 2.0
        lon_center = (settings.CITY_BOUNDS["lon_min"] + settings.CITY_BOUNDS["lon_max"]) / 2.0

        for record in weather_data:
            try:
                exists = db.query(WeatherData).filter(
                    WeatherData.data_source == "monsoon_patterns_csv",
                    WeatherData.observation_time == record["observation_time"],
                ).first()
                if exists:
                    continue

                weather = WeatherData(
                    id=str(uuid.uuid4()),
                    latitude=lat_center,
                    longitude=lon_center,
                    observation_time=record["observation_time"],
                    rainfall_mm=record.get("rainfall_mm"),
                    rainfall_cumulative_24h_mm=record.get("rainfall_cumulative_24h_mm"),
                    humidity_percent=record.get("humidity_percent"),
                    temperature_celsius=record.get("temperature_celsius"),
                    weather_alert=record.get("weather_alert"),
                    data_source="monsoon_patterns_csv",
                    is_forecast=False,
                )
                db.add(weather)
                created_count += 1
            except Exception as e:
                errors.append(f"Error ingesting weather record: {str(e)}")

        try:
            db.commit()
            logger.info(f"Ingested {created_count} weather records")
        except Exception as e:
            db.rollback()
            errors.append(f"Database commit failed (weather): {str(e)}")

        return created_count, errors
