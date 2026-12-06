import { useState } from "react";
import { Card } from "../../components/common/Card";
import { ErrorBanner } from "../../components/common/ErrorBanner";
import { LoadingSpinner } from "../../components/common/LoadingSpinner";
import { StatusBadge } from "../../components/common/StatusBadge";
import { extractApiErrorMessage } from "../../services/apiClient";
import type { MarketType } from "../../types/market";
import { useAssets, useCategories } from "./useMarkets";

export function MarketCatalogPreview() {
  const [selectedCategory, setSelectedCategory] = useState<string>("");
  const [selectedMarketType, setSelectedMarketType] = useState<string>("");

  const categoriesQuery = useCategories();
  const assetsQuery = useAssets({
    category: selectedCategory || undefined,
    market_type: (selectedMarketType as MarketType) || undefined,
  });

  return (
    <Card
      title="Dynamic Multi-Market Asset Catalog"
      subtitle="Live and OTC instruments are strictly separated. OTC remains unavailable without an authorized feed."
      actions={
        <div className="flex flex-wrap gap-2">
          <select
            aria-label="Filter by category"
            value={selectedCategory}
            onChange={(e) => setSelectedCategory(e.target.value)}
            className="rounded-lg border border-borderSubtle bg-canvas px-2.5 py-1.5 text-xs text-slate-200"
          >
            <option value="">All Categories</option>
            {categoriesQuery.data?.map((cat) => (
              <option key={cat.id} value={cat.code}>
                {cat.name}
              </option>
            ))}
          </select>

          <select
            aria-label="Filter by market type"
            value={selectedMarketType}
            onChange={(e) => setSelectedMarketType(e.target.value)}
            className="rounded-lg border border-borderSubtle bg-canvas px-2.5 py-1.5 text-xs text-slate-200"
          >
            <option value="">All Market Types</option>
            <option value="LIVE">LIVE</option>
            <option value="OTC">OTC</option>
          </select>
        </div>
      }
    >
      {assetsQuery.isLoading && <LoadingSpinner label="Loading asset catalog..." />}

      {assetsQuery.isError && (
        <ErrorBanner
          title="Asset catalog unavailable"
          message={extractApiErrorMessage(assetsQuery.error)}
        />
      )}

      {assetsQuery.data && (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-borderSubtle text-slate-400">
                <th className="py-2 pr-4 font-medium">Symbol</th>
                <th className="py-2 pr-4 font-medium">Instrument</th>
                <th className="py-2 pr-4 font-medium">Category</th>
                <th className="py-2 pr-4 font-medium">Type</th>
                <th className="py-2 pr-4 font-medium">Status</th>
                <th className="py-2 font-medium">Provider</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-borderSubtle/60">
              {assetsQuery.data.items.map((asset) => (
                <tr key={asset.id} className="hover:bg-elevated/40">
                  <td className="py-2.5 pr-4 font-mono font-medium text-slate-100">
                    {asset.symbol}
                  </td>
                  <td className="py-2.5 pr-4 text-slate-300">
                    {asset.display_name}
                  </td>
                  <td className="py-2.5 pr-4 text-slate-400">
                    {asset.category_code}
                  </td>
                  <td className="py-2.5 pr-4">
                    <StatusBadge
                      label={asset.market_type}
                      variant={asset.market_type === "LIVE" ? "success" : "warning"}
                    />
                  </td>
                  <td className="py-2.5 pr-4">
                    <StatusBadge
                      label={asset.status}
                      variant={asset.is_tradable ? "success" : "danger"}
                    />
                  </td>
                  <td className="py-2.5 font-mono text-slate-400">
                    {asset.primary_provider_code ?? "unassigned"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}
