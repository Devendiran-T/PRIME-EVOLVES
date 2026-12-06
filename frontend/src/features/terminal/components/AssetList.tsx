import { ErrorBanner } from "../../../components/common/ErrorBanner";
import { LoadingSpinner } from "../../../components/common/LoadingSpinner";
import type { Asset } from "../../../types/market";
import { AssetListItem } from "./AssetListItem";

interface AssetListProps {
  assets: Asset[];
  selectedAssetId: number | null;
  favoriteIds: number[];
  isLoading: boolean;
  errorMessage: string | null;
  onSelect: (asset: Asset) => void;
  onToggleFavorite: (assetId: number) => void;
}

export function AssetList({
  assets,
  selectedAssetId,
  favoriteIds,
  isLoading,
  errorMessage,
  onSelect,
  onToggleFavorite,
}: AssetListProps) {
  if (isLoading) {
    return (
      <div className="py-6">
        <LoadingSpinner label="Loading instruments..." />
      </div>
    );
  }

  if (errorMessage) {
    return <ErrorBanner title="Catalog unavailable" message={errorMessage} />;
  }

  if (assets.length === 0) {
    return (
      <div className="rounded-md border border-dashed border-borderSubtle p-4 text-center text-xs text-slate-400">
        No matching instruments found for the active filter.
      </div>
    );
  }

  return (
    <div className="space-y-1.5 overflow-y-auto pr-0.5">
      {assets.map((asset) => (
        <AssetListItem
          key={asset.id}
          asset={asset}
          isSelected={asset.id === selectedAssetId}
          isFavorite={favoriteIds.includes(asset.id)}
          onSelect={onSelect}
          onToggleFavorite={onToggleFavorite}
        />
      ))}
    </div>
  );
}
