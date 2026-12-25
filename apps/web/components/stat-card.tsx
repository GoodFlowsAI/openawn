export function StatCard({ label, value, helper }: { label: string; value: number | string; helper: string }) {
  return (
    <div className="card">
      <div className="text-[13px] text-muted">{label}</div>
      <div className="mt-1 font-heading text-[32px] font-semibold">{value}</div>
      <div className="helper">{helper}</div>
    </div>
  );
}
