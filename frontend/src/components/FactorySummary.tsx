
import { FactoryMetrics } from '../types';
import { MetricCard } from './MetricCard';
import {
  Activity,
  Clock,
  Package,
  TrendingUp,
  Users,
  Cpu
} from 'lucide-react';

interface FactorySummaryProps {
  metrics: FactoryMetrics;
}

const formatTime = (minutes: number): string => {
  const hours = Math.floor(minutes / 60);
  const mins = Math.round(minutes % 60);
  if (hours > 0) {
    return `${hours}h ${mins}m`;
  }
  return `${mins}m`;
};

export const FactorySummary: React.FC<FactorySummaryProps> = ({ metrics }) => {
  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
      <h2 className="text-xl font-semibold text-gray-800 mb-4">Factory Overview</h2>

      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
        <MetricCard
          title="Total Production"
          value={metrics.total_production_count.toLocaleString()}
          subtitle="units"
          icon={<Package size={24} />}
          color="green"
        />

        <MetricCard
          title="Avg. Production Rate"
          value={metrics.average_production_rate.toFixed(1)}
          subtitle="units/hour"
          icon={<TrendingUp size={24} />}
          color="blue"
        />

        <MetricCard
          title="Productive Time"
          value={formatTime(metrics.total_productive_time_minutes)}
          subtitle="total"
          icon={<Activity size={24} />}
          color="green"
        />

        <MetricCard
          title="Idle Time"
          value={formatTime(metrics.total_idle_time_minutes)}
          subtitle="total"
          icon={<Clock size={24} />}
          color="yellow"
        />

        <MetricCard
          title="Worker Utilization"
          value={`${metrics.average_worker_utilization.toFixed(0)}%`}
          subtitle={`${metrics.active_workers}/${metrics.total_workers} active`}
          icon={<Users size={24} />}
          color="purple"
        />

        <MetricCard
          title="Station Utilization"
          value={`${metrics.average_workstation_utilization.toFixed(0)}%`}
          subtitle={`${metrics.active_workstations}/${metrics.total_workstations} active`}
          icon={<Cpu size={24} />}
          color="blue"
        />
      </div>
    </div>
  );
};
