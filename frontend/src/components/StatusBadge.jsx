import { getStatusBadgeClass } from '../utils/formatters';

export default function StatusBadge({ status }) {
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${getStatusBadgeClass(
        status
      )}`}
    >
      {status}
    </span>
  );
}
