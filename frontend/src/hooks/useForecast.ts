/**
 * Hook for forecast data management
 */

import { useState, useEffect, useCallback } from 'react';
import { useRef } from 'react';
import { apiClient } from '../services/api';
import type { CityForecast, Alert, CurrentWeather, RiskAnalysis } from '../services/api';

export interface ForecastData {
    cityForecast: CityForecast | null;
    currentWeather: CurrentWeather | null;
    riskAnalysis: RiskAnalysis | null;
    alerts: Alert[];
    isLoading: boolean;
    error: string | null;
    refetch: () => Promise<void>;
}

export const useForecast = (autoRefresh: boolean = true, refreshInterval: number = 60000) => {
    const lastForecastTriggerRef = useRef<number>(0);
    const [cityForecast, setCityForecast] = useState<CityForecast | null>(null);
    const [currentWeather, setCurrentWeather] = useState<CurrentWeather | null>(null);
    const [riskAnalysis, setRiskAnalysis] = useState<RiskAnalysis | null>(null);
    const [alerts, setAlerts] = useState<Alert[]>([]);
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    const fetchForecast = useCallback(async () => {
        try {
            setIsLoading(true);
            setError(null);

            // Trigger forecast at most once per 10 minutes.
            const now = Date.now();
            if (now - lastForecastTriggerRef.current > 10 * 60 * 1000) {
                await apiClient.triggerCitywideForecast().catch(() => null);
                lastForecastTriggerRef.current = now;
            }

            const [forecastResult, alertsResult, weatherResult, riskResult] = await Promise.allSettled([
                apiClient.getCityForecast(),
                apiClient.listAlerts('active'),
                apiClient.getCurrentWeather(true),
                apiClient.getRiskAnalysis(),
            ]);

            if (forecastResult.status !== 'fulfilled') {
                throw forecastResult.reason;
            }

            setCityForecast(forecastResult.value);
            setAlerts(alertsResult.status === 'fulfilled' ? alertsResult.value : []);
            setCurrentWeather(weatherResult.status === 'fulfilled' ? weatherResult.value : null);
            setRiskAnalysis(riskResult.status === 'fulfilled' ? riskResult.value : null);
        } catch (err) {
            console.error('Error fetching forecast:', err);
            setError(err instanceof Error ? err.message : 'Failed to fetch forecast');
        } finally {
            setIsLoading(false);
        }
    }, []);

    // Auto-refresh effect
    useEffect(() => {
        if (autoRefresh) {
            // Fetch immediately
            fetchForecast();

            // Set up interval
            const interval = setInterval(fetchForecast, refreshInterval);
            return () => clearInterval(interval);
        } else {
            // Fetch once if not auto-refreshing
            fetchForecast();
        }
    }, [autoRefresh, refreshInterval, fetchForecast]);

    return {
        cityForecast,
        currentWeather,
        riskAnalysis,
        alerts,
        isLoading,
        error,
        refetch: fetchForecast,
    };
};
