interface CurrencySelectorProps {
  currencies: string[];
  value: string;
  onChange: (currency: string) => void;
}

export function CurrencySelector({
  currencies,
  value,
  onChange,
}: CurrencySelectorProps) {
  return (
    <div>
      <label
        htmlFor="deposit-currency"
        className="block text-xs font-medium text-textSecondary"
      >
        Currency
      </label>
      <select
        id="deposit-currency"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white focus:border-gold focus:outline-none"
      >
        {currencies.map((ccy) => (
          <option key={ccy} value={ccy}>
            {ccy}
          </option>
        ))}
      </select>
    </div>
  );
}
