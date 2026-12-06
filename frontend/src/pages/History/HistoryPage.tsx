import { Card } from "../../components/common/Card";

export function HistoryPage() {
  return (
    <div className="space-y-6">
      <h1 className="text-xl font-semibold text-white">Trade History</h1>
      <Card
        title="Execution Ledger"
        subtitle="Historical trade records will appear here once trading is enabled."
      >
        <p className="text-sm text-slate-400">
          No trades have been executed in the foundation phase.
        </p>
      </Card>
    </div>
  );
}
