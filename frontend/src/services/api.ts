/**
 * API Service - All backend communication
 * Connects to FastAPI backend at http://localhost:8000
 */

const API_BASE_URL = import.meta.env.VITE_API_URL || '';

export interface ApiResponse<T> {
    status: 'success' | 'error';
    data?: T;
    message?: string;
}

export interface LoginCredentials {
    username: string;
    password: string;
}

export interface RegisterData {
    email: string;
    username: string;
    password: string;
    full_name: string;
}

export interface TokenResponse {
    access_token: string;
    token_type: string;
    expires_in: number;
}

export interface CityForecast {
    generated_at: string;
    total_nodes: number;
    nodes_at_risk: number;
    critical_nodes: string[];
    high_risk_nodes: string[];
    weather_alerts: string[];
    recommended_actions: string[];
}

export interface NodeForecast {
    node_id: string;
    forecast_time: string;
    overflow_probability: number;
    risk_level: 'low' | 'medium' | 'high' | 'critical';
    confidence: number;
}

export interface Alert {
    id: string;
    node_id?: string;
    alert_type: string;
    severity: 'low' | 'medium' | 'high' | 'critical';
    message: string;
    triggered_at: string;
    acknowledged: boolean;
    expected_event_time?: string;
}

export interface CurrentWeather {
    source: 'live' | 'cache';
    age_minutes?: number;
    stale_hours?: number;
    is_stale?: boolean;
    live_error?: string;
    observation_time: string;
    temperature_celsius?: number;
    humidity_percent?: number;
    rainfall_mm?: number;
    wind_speed_kmph?: number;
    pressure_hpa?: number;
    weather_alert?: string;
}

export interface Node {
    id: string;
    name?: string;
    ward?: string;
    node_type: string;
    latitude: number;
    longitude: number;
    degree_in: number;
    degree_out: number;
    centrality_score?: number;
    is_bottleneck: boolean;
    historical_overflow_count: number;
    last_desilting_date?: string;
}

export interface NetworkNode {
    id: string;
    name?: string;
    ward?: string;
    latitude: number;
    longitude: number;
    node_type: string;
}

export interface NetworkEdge {
    id: string;
    source_node_id: string;
    target_node_id: string;
}

export interface NetworkGraph {
    nodes: NetworkNode[];
    edges: NetworkEdge[];
}

export interface RiskAnalysis {
    generated_at: string;
    forecast_timestamp?: string;
    total_nodes_analyzed: number;
    risk_distribution: {
        low: number;
        medium: number;
        high: number;
        critical: number;
    };
    critical_nodes: string[];
    high_risk_nodes: string[];
    top_risky_nodes: Array<{
        node_id: string;
        max_probability: number;
    }>;
    active_alerts: {
        total: number;
        critical: number;
        high: number;
    };
}

class ApiClient {
    private token: string | null = null;

    constructor() {
        // Load token from localStorage on init
        this.token = localStorage.getItem('access_token');
    }

    /**
     * Set authentication token
     */
    setToken(token: string) {
        this.token = token;
        localStorage.setItem('access_token', token);
    }

    /**
     * Clear authentication token
     */
    clearToken() {
        this.token = null;
        localStorage.removeItem('access_token');
    }

    /**
     * Get authentication headers
     */
    private getHeaders(includeAuth = true): HeadersInit {
        const headers: HeadersInit = {
            'Content-Type': 'application/json',
        };

        if (includeAuth && this.token) {
            headers['Authorization'] = `Bearer ${this.token}`;
        }

        return headers;
    }

    /**
     * Generic fetch wrapper with error handling
     */
    private async request<T>(
        endpoint: string,
        options: RequestInit & { requiresAuth?: boolean } = {}
    ): Promise<T> {
        const { requiresAuth = true, ...fetchOptions } = options;

        const url = `${API_BASE_URL}${endpoint}`;
        const headers = this.getHeaders(requiresAuth);

        try {
            const response = await fetch(url, {
                ...fetchOptions,
                headers: { ...headers, ...fetchOptions.headers },
            });

            // Handle 401 Unauthorized
            if (response.status === 401) {
                this.clearToken();
                window.location.href = '/login';
                throw new Error('Unauthorized - please login again');
            }

            // Handle 404
            if (response.status === 404) {
                throw new Error('Resource not found');
            }

            // Handle 500+
            if (response.status >= 500) {
                throw new Error('Server error - please try again later');
            }

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.detail || data.message || 'Request failed');
            }

            return data;
        } catch (error) {
            console.error(`API Error [${endpoint}]:`, error);
            throw error;
        }
    }

    // ==================== AUTH ENDPOINTS ====================

    async register(data: RegisterData): Promise<{ id: string; email: string; username: string; full_name: string }> {
        return this.request('/api/auth/register', {
            method: 'POST',
            body: JSON.stringify(data),
            requiresAuth: false,
        });
    }

    async login(credentials: LoginCredentials): Promise<TokenResponse> {
        const response = await this.request<TokenResponse>('/api/auth/login', {
            method: 'POST',
            body: JSON.stringify(credentials),
            requiresAuth: false,
        });

        if (response.access_token) {
            this.setToken(response.access_token);
        }

        return response;
    }

    async getCurrentUser(): Promise<any> {
        return this.request('/api/auth/me', {
            method: 'GET',
            requiresAuth: true,
        });
    }

    // ==================== PREDICTIONS ENDPOINTS ====================

    async triggerCitywideForecast(): Promise<any> {
        return this.request('/api/predictions/forecast/city', {
            method: 'POST',
            requiresAuth: true,
        });
    }

    async getCityForecast(): Promise<CityForecast> {
        return this.request('/api/predictions/forecast/city', {
            method: 'GET',
            requiresAuth: true,
        });
    }

    async getNodeForecast(nodeId: string): Promise<any> {
        return this.request(`/api/predictions/forecast/node/${nodeId}`, {
            method: 'GET',
            requiresAuth: true,
        });
    }

    async getHistoricalPredictions(nodeId: string, days: number = 7): Promise<any> {
        return this.request(`/api/predictions/historical/${nodeId}?days=${days}`, {
            method: 'GET',
            requiresAuth: true,
        });
    }

    async getPredictionStats(): Promise<any> {
        return this.request('/api/predictions/stats', {
            method: 'GET',
            requiresAuth: true,
        });
    }

    async getRiskAnalysis(): Promise<RiskAnalysis> {
        // Derive risk analysis from stable endpoints to avoid backend route drift.
        const cityForecast = await this.getCityForecast();
        const alerts = await this.listAlerts('active').catch(() => []);

        const criticalCount = cityForecast.critical_nodes.length;
        const highCount = cityForecast.high_risk_nodes.length;
        const activeCritical = alerts.filter((a) => a.severity === 'critical').length;
        const activeHigh = alerts.filter((a) => a.severity === 'high').length;
        const mediumCount = alerts.filter((a) => a.severity === 'medium').length;
        const lowCount = Math.max(cityForecast.total_nodes - criticalCount - highCount - mediumCount, 0);

        return {
            generated_at: new Date().toISOString(),
            total_nodes_analyzed: cityForecast.total_nodes,
            risk_distribution: {
                low: lowCount,
                medium: mediumCount,
                high: highCount,
                critical: criticalCount,
            },
            critical_nodes: cityForecast.critical_nodes,
            high_risk_nodes: cityForecast.high_risk_nodes,
            top_risky_nodes: [
                ...cityForecast.critical_nodes.slice(0, 5).map((node_id) => ({ node_id, max_probability: 0.95 })),
                ...cityForecast.high_risk_nodes.slice(0, 5).map((node_id) => ({ node_id, max_probability: 0.75 })),
            ],
            active_alerts: {
                total: alerts.length,
                critical: activeCritical,
                high: activeHigh,
            },
        };
    }

    async getCurrentWeather(refresh: boolean = true): Promise<CurrentWeather> {
        return this.request(`/api/weather/current?refresh=${refresh ? 'true' : 'false'}`, {
            method: 'GET',
            requiresAuth: true,
        });
    }

    // ==================== ALERTS ENDPOINTS ====================

    async listAlerts(statusFilter: string = 'active'): Promise<Alert[]> {
        return this.request(`/api/alerts/?status_filter=${statusFilter}`, {
            method: 'GET',
            requiresAuth: true,
        });
    }

    async createAlert(alertData: any): Promise<Alert> {
        return this.request('/api/alerts/', {
            method: 'POST',
            body: JSON.stringify(alertData),
            requiresAuth: true,
        });
    }

    async acknowledgeAlert(alertId: string): Promise<any> {
        return this.request(`/api/alerts/${alertId}/acknowledge`, {
            method: 'PATCH',
            requiresAuth: true,
        });
    }

    async resolveAlert(alertId: string): Promise<any> {
        return this.request(`/api/alerts/${alertId}/resolve`, {
            method: 'PATCH',
            requiresAuth: true,
        });
    }

    // ==================== NODES ENDPOINTS ====================

    async listNodes(filters?: { nodeType?: string; ward?: string; atRisk?: boolean }): Promise<Node[]> {
        const params = new URLSearchParams();
        if (filters?.nodeType) params.append('node_type', filters.nodeType);
        if (filters?.ward) params.append('ward', filters.ward);
        if (filters?.atRisk) params.append('at_risk', 'true');

        return this.request(`/api/nodes/?${params.toString()}`, {
            method: 'GET',
            requiresAuth: true,
        });
    }

    async getNode(nodeId: string): Promise<Node> {
        return this.request(`/api/nodes/${nodeId}`, {
            method: 'GET',
            requiresAuth: true,
        });
    }

    async createNode(nodeData: any): Promise<Node> {
        return this.request('/api/nodes/', {
            method: 'POST',
            body: JSON.stringify(nodeData),
            requiresAuth: true,
        });
    }

    async updateNode(nodeId: string, updateData: any): Promise<Node> {
        return this.request(`/api/nodes/${nodeId}`, {
            method: 'PATCH',
            body: JSON.stringify(updateData),
            requiresAuth: true,
        });
    }

    async getNodeConnectivity(nodeId: string): Promise<any> {
        return this.request(`/api/nodes/${nodeId}/connectivity`, {
            method: 'GET',
            requiresAuth: true,
        });
    }

    async getNodeMaintenanceHistory(nodeId: string, days: number = 30): Promise<any> {
        return this.request(`/api/nodes/${nodeId}/maintenance-history?days=${days}`, {
            method: 'GET',
            requiresAuth: true,
        });
    }

    async getNetworkGraph(): Promise<NetworkGraph> {
        // Build graph from stable existing endpoints.
        const nodes = await this.listNodes();
        const connectivity = await Promise.all(
            nodes.map(async (node) => {
                try {
                    const data = await this.getNodeConnectivity(node.id);
                    return { nodeId: node.id, data };
                } catch {
                    return { nodeId: node.id, data: null };
                }
            })
        );

        const edgeMap = new Map<string, NetworkEdge>();
        for (const item of connectivity) {
            const outgoing = item.data?.outgoing_edges || [];
            for (const edge of outgoing) {
                const id = String(edge.edge_id || `${item.nodeId}_${edge.to_node}`);
                if (!edgeMap.has(id)) {
                    edgeMap.set(id, {
                        id,
                        source_node_id: item.nodeId,
                        target_node_id: String(edge.to_node),
                    });
                }
            }
        }

        return {
            nodes: nodes.map((n) => ({
                id: n.id,
                name: n.name,
                ward: n.ward,
                latitude: n.latitude,
                longitude: n.longitude,
                node_type: n.node_type,
            })),
            edges: Array.from(edgeMap.values()),
        };
    }

    // ==================== HEALTH CHECK ====================

    async healthCheck(): Promise<any> {
        return this.request('/health', {
            method: 'GET',
            requiresAuth: false,
        });
    }
}

// Export singleton instance
export const apiClient = new ApiClient();
