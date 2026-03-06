/**
 * Updated Dashboard with Real Backend Data
 */

import React from 'react';
import { Droplets, AlertTriangle, Activity, MapPin, Loader } from 'lucide-react';
import { useForecast } from '../hooks/useForecast';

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

const Dashboard: React.FC = () => {
    const { cityForecast, currentWeather, alerts, isLoading, error } = useForecast(true, 60000);

    // Extract node info from labels (simplified - assumes node_XXX format)
    const extractNodeLabel = (nodeId: string) => {
        // In production, fetch actual node details from backend
        const nodeMap: Record<string, string> = {
            'node_001': 'Sellur Main Road',
            'node_002': 'Goripalayam Junction',
            'node_003': 'Meenakshi Amman West St',
            'node_004': 'Arapalayam Bus Stand',
            'node_005': 'Vandiyur Lake Outfall',
            'node_006': 'Anna Nagar 80ft Road',
        };
        return nodeMap[nodeId] || nodeId;
    };

    return (
        <div className="flex flex-col gap-8 h-full">
            {/* Error State */}
            {error && (
                <div className="p-4 bg-danger/10 border border-danger/20 rounded-lg text-danger text-sm">
                    ⚠️ {error}
                </div>
            )}

            {/* Stats Grid */}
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
                            value={cityForecast?.critical_nodes.length || 0}
                            color="warning"
                        />
                        <StatCard
                            icon={Activity}
                            label="Active Alerts"
                            value={alerts.length}
                            color="accent"
                        />
                        <StatCard
                            icon={MapPin}
                            label="Current Temperature"
                            value={
                                currentWeather?.temperature_celsius !== undefined &&
                                currentWeather?.temperature_celsius !== null
                                    ? `${Math.round(currentWeather.temperature_celsius)} C`
                                    : '--'
                            }
                            color="info"
                        />
                    </>
                )}
            </div>

            {/* Live Climate Strip */}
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
                            {currentWeather?.wind_speed_kmph !== undefined && currentWeather?.wind_speed_kmph !== null
                                ? `${Math.round(currentWeather.wind_speed_kmph)} km/h`
                                : '--'}
                        </span>
                    </span>
                    <span className="text-gray-500">
                        Source: {currentWeather?.source || 'n/a'}
                        {currentWeather?.source === 'cache' && currentWeather?.age_minutes !== undefined
                            ? ` (${currentWeather.age_minutes}m old)`
                            : ''}
                    </span>
                </div>
            )}

            {/* Main Content Area */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8 flex-1">
                {/* Map Visualization Preview */}
                <div className="lg:col-span-2 glass-panel p-6 flex flex-col gap-4 min-h-[500px]">
                    <div className="flex items-center justify-between">
                        <h2 className="text-lg font-semibold tracking-wide">Madurai Digital Twin Map</h2>
                        <div className="flex gap-2">
                            <span className="px-3 py-1 bg-white/5 rounded-lg text-xs font-medium cursor-pointer hover:bg-white/10">
                                Ward 23: Sellur
                            </span>
                            <span className="px-3 py-1 bg-white/5 rounded-lg text-xs font-medium cursor-pointer hover:bg-white/10">
                                Ward 45: Goripalayam
                            </span>
                        </div>
                    </div>

                    <div className="flex-1 rounded-xl bg-gradient-to-br from-gray-900 to-black border border-white/5 flex items-center justify-center relative overflow-hidden">
                        {/* Map Placeholder - Ready for integration with Leaflet/Mapbox */}
                        <div className="absolute inset-0 opacity-20 pointer-events-none bg-[radial-gradient(circle_at_center,_var(--tw-gradient-stops))] from-blue-500/20 via-transparent to-transparent" />
                        <div className="z-10 flex flex-col items-center gap-4 text-center p-8">
                            <div className="w-20 h-20 rounded-full bg-blue-500/10 flex items-center justify-center border border-blue-500/20 animate-pulse">
                                <MapPin className="w-10 h-10 text-blue-500" />
                            </div>
                            <div className="max-w-xs">
                                <div className="text-lg font-medium text-white mb-2">GeoJSON Map Ready</div>
                                <p className="text-sm text-gray-500">
                                    {isLoading ? 'Loading map data...' : 'Integrating high-fidelity drainage network visualization'}
                                </p>
                            </div>
                        </div>
                    </div>

                    {/* Weather Alerts */}
                    {cityForecast?.weather_alerts && cityForecast.weather_alerts.length > 0 && (
                        <div className="mt-4 p-4 bg-warning/10 border border-warning/20 rounded-lg text-sm text-warning">
                            ⚠️ Active Weather Alert: {cityForecast.weather_alerts.join(', ')}
                        </div>
                    )}
                </div>

                {/* Side Panel: Active Alerts */}
                <div className="glass-panel p-6 flex flex-col gap-6 overflow-hidden">
                    <div className="flex items-center justify-between">
                        <h2 className="text-lg font-semibold tracking-wide">Active Alerts</h2>
                        {isLoading && <Loader className="w-4 h-4 animate-spin text-blue-500" />}
                    </div>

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
                                <p className="text-xs mt-1">System is operating normally</p>
                            </div>
                        )}
                    </div>

                    <div className="mt-auto pt-6 border-t border-white/5">
                        <div className="bg-primary/10 border border-primary/20 rounded-xl p-4">
                            <div className="text-xs font-bold text-primary mb-1 uppercase tracking-tighter">Proactive Desilting</div>
                            {cityForecast?.recommended_actions && cityForecast.recommended_actions.length > 0 ? (
                                <>
                                    <p className="text-sm text-gray-400 leading-relaxed mb-3">
                                        {cityForecast.recommended_actions[0]}
                                    </p>
                                    <button className="w-full py-2 bg-primary text-white text-xs font-bold rounded-lg hover:bg-blue-600 transition-colors shadow-lg shadow-blue-500/20">
                                        Generate Roadmap
                                    </button>
                                </>
                            ) : (
                                <p className="text-sm text-gray-400">All systems normal. Monitoring continues.</p>
                            )}
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default Dashboard;
