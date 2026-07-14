interface RunStatusBadgeProps {
  status: string;
}

const statusConfig: Record<string, { className: string; label: string }> = {
  success: { className: 'badge-success', label: 'Success' },
  started: { className: 'badge-info', label: 'Started' },
  cleaning: { className: 'badge-info', label: 'Cleaning' },
  validating: { className: 'badge-info', label: 'Validating' },
  analyzing: { className: 'badge-info', label: 'Analyzing' },
  advising: { className: 'badge-info', label: 'Advising' },
  advising_complete: { className: 'badge-info', label: 'Advising Done' },
  critiquing: { className: 'badge-info', label: 'Critiquing' },
  retrying_cleaning: { className: 'badge-warning', label: 'Retrying Clean' },
  retrying_executive: { className: 'badge-warning', label: 'Retrying Exec' },
  failed: { className: 'badge-danger', label: 'Failed' },
  failed_validation: { className: 'badge-danger', label: 'Validation Failed' },
};

export default function RunStatusBadge({ status }: RunStatusBadgeProps) {
  const config = statusConfig[status] || { className: 'badge-neutral', label: status };
  return <span className={`badge ${config.className}`}>{config.label}</span>;
}
