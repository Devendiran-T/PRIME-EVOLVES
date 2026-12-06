import { Card } from "../../components/common/Card";
import { MarketCatalogPreview } from "../../features/markets/MarketCatalogPreview";

export function AdminPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-white">
          Admin Console Foundation
        </h1>
        <p className="mt-1 text-sm text-slate-400">
          Asset availability, provider configuration, and compliance controls
          will be managed here.
        </p>
      </div>

      <Card
        title="Operational Safeguards"
        subtitle="Real-money trading and unauthorized OTC feeds are blocked by default."
      >
        <p className="text-sm text-slate-400">
          Administrative mutation endpoints are deferred to the admin management
          phase.
        </p>
      </Card>

      <MarketCatalogPreview />
    </div>
  );
}
