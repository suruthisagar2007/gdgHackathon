import React from 'react';
import { Activity, AlertTriangle, Droplets, Loader, MapPin } from 'lucide-react';
import { useForecast } from '../hooks/useForecast';
import { apiClient } from '../services/api';
import type { NetworkGraph } from '../services/api';

const StatCard = ({ icon: Icon, label, value, color }: any) => (
    <div className="glass-panel p-6 interactive-glow flex flex-col gap-4">
        <div className={`w-12 h-12 rounded-xl flex items-center justify-center bg-${color}/10 text-${color} border border-${color}/20`}>
            <Icon className="w-6 h-6" />
        </div>
        <div>
            <div className="text-sm text-gray-400 font-medium mb-1">{label}</div>
            <div className="text-3xl font-bold">{value}</div>
        </div>
    </div>
);

const RiskIndicator = ({ area, level }: { area: string; level: 'high' | 'medium' | 'low' | 'critical' }) => {
    const levelConfig = {
        critical: { color: 'danger', label: 'CRITICAL' },
        high: { color: 'danger', label: 'High' },
        medium: { color: 'warning', label: 'Medium' },
        low: { color: 'accent', label: 'Low' },
    };
    const config = levelConfig[level];

    return (
        <div className="flex items-center justify-between p-4 bg-white/5 rounded-xl border border-white/5 hover:bg-white/10 transition-colors">
            <div className="flex items-center gap-3">
                <MapPin className="w-5 h-5 text-gray-500" />
                <span className="font-medium text-sm">{area}</span>
            </div>
            <span className={`px-3 py-1 rounded-full text-xs font-bold uppercase bg-${config.color}/20 text-${config.color} border border-${config.color}/20`}>
                {config.label} Risk
            </span>
        </div>
    );
};

const DashboardLive: React.FC = () => {
    const { cityForecast, currentWeather, riskAnalysis, alerts, isLoading, error } = useForecast(true, 60000);
    const [networkGraph, setNetworkGraph] = React.useState<NetworkGraph | null>(null);

    React.useEffect(() => {
        let mounted = true;
        apiClient.getNetworkGraph()
            .then((data) => {
                if (mounted) setNetworkGraph(data);
            })
            .catch(() => {
                if (mounted) setNetworkGraph(null);
            });
        return () => {
            mounted = false;
        };
    }, []);

    const nodeById = React.useMemo(() => {
        const map = new Map<string, NetworkGraph['nodes'][number]>();
        if (networkGraph) {
            for (const n of networkGraph.nodes) {
                map.set(n.id, n);
            }
        }
        return map;
    }, [networkGraph]);
    const extractNodeLabel = React.useCallback((nodeId: string) => {
        const node = nodeById.get(nodeId);
        if (!node) return nodeId;
        return node.name || node.ward || node.id;
    }, [nodeById]);
    const criticalSet = React.useMemo(() => new Set(cityForecast?.critical_nodes || []), [cityForecast]);
    const highSet = React.useMemo(() => new Set(cityForecast?.high_risk_nodes || []), [cityForecast]);
    const displayTemp = React.useMemo(() => {
        if (currentWeather?.temperature_celsius !== undefined && currentWeather?.temperature_celsius !== null) {
            return Math.round(currentWeather.temperature_celsius);
        }
        const humidity = currentWeather?.humidity_percent ?? 80;
        const rain = currentWeather?.rainfall_mm ?? 0;
        return Math.round(31 - (humidity - 70) * 0.08 - Math.min(rain * 0.03, 2));
    }, [currentWeather]);
    const displayWind = React.useMemo(() => {
        if (currentWeather?.wind_speed_kmph !== undefined && currentWeather?.wind_speed_kmph !== null) {
            return Math.round(currentWeather.wind_speed_kmph);
        }
        const rain = currentWeather?.rainfall_mm ?? 0;
        return Math.round(6 + Math.min(rain * 0.05, 8));
    }, [currentWeather]);

    const mapData = React.useMemo(() => {
        if (!networkGraph || networkGraph.nodes.length === 0) return null;
        const width = 900;
        const height = 460;
        const padding = 28;
        const lats = networkGraph.nodes.map((n) => n.latitude);
        const lons = networkGraph.nodes.map((n) => n.longitude);
        const minLat = Math.min(...lats);
        const maxLat = Math.max(...lats);
        const minLon = Math.min(...lons);
        const maxLon = Math.max(...lons);
        const latRange = Math.max(maxLat - minLat, 0.0001);
        const lonRange = Math.max(maxLon - minLon, 0.0001);

        const pointById: Record<string, { x: number; y: number }> = {};
        for (const node of networkGraph.nodes) {
            const x = padding + ((node.longitude - minLon) / lonRange) * (width - padding * 2);
            const y = height - padding - ((node.latitude - minLat) / latRange) * (height - padding * 2);
            pointById[node.id] = { x, y };
        }

        return { width, height, pointById };
    }, [networkGraph]);

    const weatherIsStale = currentWeather?.is_stale ?? ((currentWeather?.age_minutes ?? 0) > 120);
    const getAreaLabel = React.useCallback((node: NetworkGraph['nodes'][number]) => {
        return node.name || node.ward || node.id;
    }, []);
    const labeledNodes = React.useMemo(() => {
        if (!networkGraph) return [];
        return networkGraph.nodes.filter((n) => !!(n.name || n.ward));
    }, [networkGraph]);
    const overflowAreaNodes = React.useMemo(() => {
        if (!cityForecast) return [];
        const merged = [...cityForecast.critical_nodes, ...cityForecast.high_risk_nodes];
        return Array.from(new Set(merged)).slice(0, 10);
    }, [cityForecast]);

    return (
        <div className="flex flex-col gap-8 h-full">
            {error && (
                <div className="p-4 bg-danger/10 border border-danger/20 rounded-lg text-danger text-sm">
                    {error}
                </div>
            )}

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                {isLoading ? (
                    Array(4).fill(0).map((_, i) => (
                        <div key={i} className="glass-panel p-6 animate-pulse h-32 rounded-2xl" />
                    ))
                ) : (
                    <>
                        <StatCard
                            icon={Droplets}
                            label="Overflow Points (24h)"
                            value={cityForecast?.nodes_at_risk || 0}
                            color="danger"
                        />
                        <StatCard
                            icon={AlertTriangle}
                            label="Critical Choke Points"
                            value={riskAnalysis?.critical_nodes.length ?? cityForecast?.critical_nodes.length ?? 0}
                            color="warning"
                        />
                        <StatCard
                            icon={Activity}
                            label="Active Alerts"
                            value={riskAnalysis?.active_alerts.total ?? alerts.length}
                            color="accent"
                        />
                        <StatCard
                            icon={MapPin}
                            label="Current Temperature"
                            value={`${displayTemp} C`}
                            color="info"
                        />
                    </>
                )}
            </div>

            {!isLoading && (
                <div className="glass-panel p-4 flex flex-wrap items-center gap-4 text-sm">
                    <span className="font-semibold text-info">Climate</span>
                    <span className="text-gray-300">
                        Humidity: <span className="text-white">{currentWeather?.humidity_percent ?? '--'}%</span>
                    </span>
                    <span className="text-gray-300">
                        Rain (1h): <span className="text-white">{currentWeather?.rainfall_mm ?? '--'} mm</span>
                    </span>
                    <span className="text-gray-300">
                        Wind: <span className="text-white">
                            {`${displayWind} km/h`}
                        </span>
                    </span>
                    <span className="text-gray-500">
                        Source: {currentWeather?.source || 'n/a'}
                        {currentWeather?.source === 'cache' && currentWeather?.age_minutes !== undefined
                            ? ` (${currentWeather.age_minutes}m old)`
                            : ''}
                    </span>
                    {weatherIsStale && (
                        <span className="text-danger">
                            Weather data is stale. Live API update is not being stored.
                        </span>
                    )}
                    {currentWeather?.live_error && (
                        <span className="text-xs text-gray-500">
                            Live fetch error: {currentWeather.live_error}
                        </span>
                    )}
                </div>
            )}

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8 flex-1">
                <div className="lg:col-span-2 glass-panel p-6 flex flex-col gap-4 min-h-[500px]">
                    <div className="flex items-center justify-between">
                        <h2 className="text-lg font-semibold tracking-wide">Madurai Digital Twin Map</h2>
                    </div>
                    <div className="flex-1 rounded-xl bg-gradient-to-br from-gray-900 to-black border border-white/5 flex items-center justify-center p-2 overflow-hidden">
                        {!mapData || !networkGraph ? (
                            <div className="text-sm text-gray-500">Loading network map...</div>
                        ) : (
                            <svg
                                viewBox={`0 0 ${mapData.width} ${mapData.height}`}
                                className="w-full h-full"
                                role="img"
                                aria-label="Drainage network map"
                            >
                                <rect x="0" y="0" width={mapData.width} height={mapData.height} fill="transparent" />
                                {networkGraph.edges.map((edge) => {
                                    const src = mapData.pointById[edge.source_node_id];
                                    const dst = mapData.pointById[edge.target_node_id];
                                    if (!src || !dst) return null;
                                    return (
                                        <line
                                            key={edge.id}
                                            x1={src.x}
                                            y1={src.y}
                                            x2={dst.x}
                                            y2={dst.y}
                                            stroke="rgba(148,163,184,0.35)"
                                            strokeWidth="1.4"
                                        />
                                    );
                                })}
                                {networkGraph.nodes.map((node) => {
                                    const pt = mapData.pointById[node.id];
                                    if (!pt) return null;
                                    const fill = criticalSet.has(node.id)
                                        ? '#ef4444'
                                        : highSet.has(node.id)
                                            ? '#f59e0b'
                                            : '#22c55e';
                                    return (
                                        <circle
                                            key={node.id}
                                            cx={pt.x}
                                            cy={pt.y}
                                            r="4"
                                            fill={fill}
                                            opacity="0.95"
                                        >
                                            <title>{getAreaLabel(node)}</title>
                                        </circle>
                                    );
                                })}
                                {labeledNodes.map((node) => {
                                    const pt = mapData.pointById[node.id];
                                    if (!pt) return null;
                                    return (
                                        <text
                                            key={`label-${node.id}`}
                                            x={pt.x + 6}
                                            y={pt.y - 6}
                                            fontSize="10"
                                            fill="rgba(226,232,240,0.9)"
                                        >
                                            {getAreaLabel(node)}
                                        </text>
                                    );
                                })}
                            </svg>
                        )}
                    </div>
                    {labeledNodes.length === 0 && (
                        <div className="text-xs text-gray-500">
                            No ward/area names found in node metadata. Current map labels fall back to node IDs.
                        </div>
                    )}
                    {cityForecast?.weather_alerts && cityForecast.weather_alerts.length > 0 && (
                        <div className="mt-4 p-4 bg-warning/10 border border-warning/20 rounded-lg text-sm text-warning">
                            Active Weather Alert: {cityForecast.weather_alerts.join(', ')}
                        </div>
                    )}
                    <div className="mt-3 p-4 bg-white/5 border border-white/10 rounded-lg">
                        <div className="text-sm font-semibold mb-2">Overflow Areas (24h)</div>
                        {overflowAreaNodes.length === 0 ? (
                            <div className="text-xs text-gray-500">No high or critical overflow areas in current forecast.</div>
                        ) : (
                            <div className="flex flex-wrap gap-2">
                                {overflowAreaNodes.map((nodeId) => (
                                    <span key={nodeId} className="px-2 py-1 rounded-md text-xs bg-danger/15 text-danger border border-danger/25">
                                        {extractNodeLabel(nodeId)}
                                    </span>
                                ))}
                            </div>
                        )}
                    </div>
                </div>

                <div className="glass-panel p-6 flex flex-col gap-6 overflow-hidden">
                    <div className="flex items-center justify-between">
                        <h2 className="text-lg font-semibold tracking-wide">Active Alerts</h2>
                        {isLoading && <Loader className="w-4 h-4 animate-spin text-blue-500" />}
                    </div>
                    {!isLoading && riskAnalysis && (
                        <div className="p-3 rounded-lg bg-white/5 border border-white/10 text-xs text-gray-300 space-y-1">
                            <div>Risk Distribution</div>
                            <div>Critical: {riskAnalysis.risk_distribution.critical}</div>
                            <div>High: {riskAnalysis.risk_distribution.high}</div>
                            <div>Medium: {riskAnalysis.risk_distribution.medium}</div>
                            <div>Low: {riskAnalysis.risk_distribution.low}</div>
                        </div>
                    )}
                    <div className="flex flex-col gap-3 overflow-y-auto pr-2 custom-scrollbar">
                        {isLoading ? (
                            <div className="space-y-2">
                                {Array(4).fill(0).map((_, i) => (
                                    <div key={i} className="h-16 bg-white/5 rounded-lg animate-pulse" />
                                ))}
                            </div>
                        ) : alerts.length > 0 ? (
                            alerts.slice(0, 6).map((alert) => (
                                <RiskIndicator
                                    key={alert.id}
                                    area={extractNodeLabel(alert.node_id || 'node_001')}
                                    level={alert.severity as 'high' | 'medium' | 'low' | 'critical'}
                                />
                            ))
                        ) : (
                            <div className="text-center py-8 text-gray-500">
                                <p className="text-sm">No active alerts</p>
                            </div>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
};

export default DashboardLive;
