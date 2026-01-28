import { useState, useEffect, useCallback } from 'react';
import { DashboardData, SeedDataResponse } from './types';
import { FactorySummary } from './components/FactorySummary';
import { WorkersTable } from './components/WorkersTable';
import { WorkstationsTable } from './components/WorkstationsTable';
import { RefreshCw, Database, AlertCircle } from 'lucide-react';

// Use environment variable for production, fallback to /api for local dev
const API_BASE = import.meta.env.VITE_API_URL
  ? `${import.meta.env.VITE_API_URL}/api`
  : '/api';

function App() {
  const [dashboardData, setDashboardData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [seeding, setSeeding] = useState(false);
  const [selectedWorkerId, setSelectedWorkerId] = useState<string | null>(null);
  const [selectedStationId, setSelectedStationId] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);

  const fetchDashboard = useCallback(async () => {
    try {
      setRefreshing(true);
      const response = await fetch(`${API_BASE}/dashboard`);
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      const data: DashboardData = await response.json();
      setDashboardData(data);
      setLastUpdated(new Date());
      setError(null);
    } catch (err) {
      console.error('Failed to fetch dashboard data:', err);
      setError(err instanceof Error ? err.message : 'Failed to fetch data');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  const seedDatabase = async (days: number = 7, clearExisting: boolean = false) => {
    try {
      setSeeding(true);
      const response = await fetch(
        `${API_BASE}/seed?days=${days}&clear_existing=${clearExisting}`,
        { method: 'POST' }
      );
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      const result: SeedDataResponse = await response.json();
      alert(`Seeded: ${result.events_created} events for ${result.workers_created} workers`);
      await fetchDashboard();
    } catch (err) {
      console.error('Failed to seed database:', err);
      alert('Failed to seed database: ' + (err instanceof Error ? err.message : 'Unknown error'));
    } finally {
      setSeeding(false);
    }
  };

  useEffect(() => {
    fetchDashboard();

    // Auto-refresh every 30 seconds
    const interval = setInterval(fetchDashboard, 30000);
    return () => clearInterval(interval);
  }, [fetchDashboard]);

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <RefreshCw className="w-12 h-12 text-blue-500 animate-spin mx-auto" />
          <p className="mt-4 text-gray-600">Loading dashboard...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center max-w-md">
          <AlertCircle className="w-12 h-12 text-red-500 mx-auto" />
          <h2 className="mt-4 text-xl font-semibold text-gray-800">Error Loading Dashboard</h2>
          <p className="mt-2 text-gray-600">{error}</p>
          <button
            onClick={fetchDashboard}
            className="mt-4 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  if (!dashboardData) {
    return null;
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-blue-600 rounded-lg flex items-center justify-center">
                <span className="text-white font-bold text-lg">TE</span>
              </div>
              <div>
                <h1 className="text-2xl font-bold text-gray-900">ThirdEye</h1>
                <p className="text-sm text-gray-500">Worker Productivity Dashboard</p>
              </div>
            </div>

            <div className="flex items-center space-x-4">
              {lastUpdated && (
                <span className="text-sm text-gray-500">
                  Last updated: {lastUpdated.toLocaleTimeString()}
                </span>
              )}

              <button
                onClick={() => fetchDashboard()}
                disabled={refreshing}
                className="inline-flex items-center px-3 py-2 border border-gray-300 rounded-lg text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 disabled:opacity-50 transition-colors"
              >
                <RefreshCw className={`w-4 h-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
                Refresh
              </button>

              <div className="relative group">
                <button
                  disabled={seeding}
                  className="inline-flex items-center px-3 py-2 border border-blue-300 rounded-lg text-sm font-medium text-blue-700 bg-blue-50 hover:bg-blue-100 disabled:opacity-50 transition-colors"
                >
                  <Database className={`w-4 h-4 mr-2 ${seeding ? 'animate-pulse' : ''}`} />
                  Seed Data
                </button>
                <div className="absolute right-0 mt-2 w-48 bg-white rounded-lg shadow-lg border border-gray-200 hidden group-hover:block z-10">
                  <div className="py-1">
                    <button
                      onClick={() => seedDatabase(7, false)}
                      className="block w-full px-4 py-2 text-sm text-gray-700 hover:bg-gray-100 text-left"
                    >
                      Add 7 days of data
                    </button>
                    <button
                      onClick={() => seedDatabase(1, false)}
                      className="block w-full px-4 py-2 text-sm text-gray-700 hover:bg-gray-100 text-left"
                    >
                      Add 1 day of data
                    </button>
                    <button
                      onClick={() => seedDatabase(7, true)}
                      className="block w-full px-4 py-2 text-sm text-red-600 hover:bg-red-50 text-left"
                    >
                      Reset & seed fresh
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="space-y-6">
          {/* Factory Summary */}
          <FactorySummary metrics={dashboardData.factory_metrics} />

          {/* Workers and Workstations */}
          <div className="grid grid-cols-1 gap-6">
            <WorkersTable
              workers={dashboardData.worker_metrics}
              selectedWorkerId={selectedWorkerId}
              onSelectWorker={setSelectedWorkerId}
            />

            <WorkstationsTable
              workstations={dashboardData.workstation_metrics}
              selectedStationId={selectedStationId}
              onSelectStation={setSelectedStationId}
            />
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="bg-white border-t border-gray-200 mt-8">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <p className="text-sm text-gray-500 text-center">
            ThirdEye AI-Powered Worker Productivity Dashboard |
            Data refreshes automatically every 30 seconds
          </p>
        </div>
      </footer>
    </div>
  );
}

export default App;
