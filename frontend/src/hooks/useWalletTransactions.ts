import { useQuery } from "@tanstack/react-query";
import { walletService } from "../services/walletService";
import type { TransactionQueryParams } from "../types/wallet";

export function useWalletTransactions(params: TransactionQueryParams) {
  return useQuery({
    queryKey: ["wallet-transactions", params],
    queryFn: () => walletService.listTransactions(params),
    staleTime: 10_000,
    retry: false,
  });
}
