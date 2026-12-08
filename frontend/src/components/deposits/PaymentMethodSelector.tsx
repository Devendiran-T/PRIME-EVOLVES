import type { PaymentMethod } from "../../services/depositService";
import { PaymentMethodCard } from "./PaymentMethodCard";

interface PaymentMethodSelectorProps {
  methods: PaymentMethod[];
  selectedMethodCode: string;
  onSelect: (methodCode: string) => void;
}

export function PaymentMethodSelector({
  methods,
  selectedMethodCode,
  onSelect,
}: PaymentMethodSelectorProps) {
  return (
    <div className="grid gap-3 sm:grid-cols-2">
      {methods.map((method) => (
        <PaymentMethodCard
          key={method.method_code}
          method={method}
          selected={method.method_code === selectedMethodCode}
          onSelect={onSelect}
        />
      ))}
    </div>
  );
}
