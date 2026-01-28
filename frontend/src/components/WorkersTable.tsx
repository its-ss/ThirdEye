
import { WorkerMetrics } from '../types';
import { StatusBadge } from './StatusBadge';
import { ProgressBar } from './ProgressBar';

interface WorkersTableProps {
  workers: WorkerMetrics[];
  selectedWorkerId: string | null;
  onSelectWorker: (workerId: string | null) => void;
}

const formatTime = (minutes: number): string => {
  const hours = Math.floor(minutes / 60);
  const mins = Math.round(minutes % 60);
  if (hours > 0) {
    return `${hours}h ${mins}m`;
  }
  return `${mins}m`;
};

export const WorkersTable: React.FC<WorkersTableProps> = ({
  workers,
  selectedWorkerId,
  onSelectWorker,
}) => {
  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
      <div className="px-6 py-4 border-b border-gray-200 flex justify-between items-center">
        <h2 className="text-xl font-semibold text-gray-800">Workers</h2>
        {selectedWorkerId && (
          <button
            onClick={() => onSelectWorker(null)}
            className="text-sm text-blue-600 hover:text-blue-800"
          >
            Clear filter
          </button>
        )}
      </div>

      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Worker
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Status
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Active Time
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Idle Time
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Utilization
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Units Produced
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Units/Hour
              </th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {workers
              .filter(w => !selectedWorkerId || w.worker_id === selectedWorkerId)
              .map((worker) => (
                <tr
                  key={worker.worker_id}
                  className={`hover:bg-gray-50 cursor-pointer transition-colors ${
                    selectedWorkerId === worker.worker_id ? 'bg-blue-50' : ''
                  }`}
                  onClick={() => onSelectWorker(
                    selectedWorkerId === worker.worker_id ? null : worker.worker_id
                  )}
                >
                  <td className="px-6 py-4 whitespace-nowrap">
                    <div>
                      <div className="text-sm font-medium text-gray-900">
                        {worker.worker_name}
                      </div>
                      <div className="text-xs text-gray-500">
                        {worker.worker_id}
                        {worker.current_workstation && (
                          <span className="ml-2">@ {worker.current_workstation}</span>
                        )}
                      </div>
                    </div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <StatusBadge status={worker.current_status} />
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                    {formatTime(worker.total_active_time_minutes)}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                    {formatTime(worker.total_idle_time_minutes)}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <div className="w-32">
                      <ProgressBar
                        value={worker.utilization_percentage}
                        color={worker.utilization_percentage >= 70 ? 'green' : worker.utilization_percentage >= 40 ? 'yellow' : 'red'}
                      />
                    </div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                    {worker.total_units_produced.toLocaleString()}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                    {worker.units_per_hour.toFixed(1)}
                  </td>
                </tr>
              ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
