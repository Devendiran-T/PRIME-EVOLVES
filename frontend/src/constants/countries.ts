export interface CountryOption {
  code: string;
  name: string;
  dialCode: string;
  minDigits: number;
  maxDigits: number;
}

export const COUNTRY_OPTIONS: CountryOption[] = [
  { code: "GB", name: "United Kingdom", dialCode: "+44", minDigits: 9, maxDigits: 11 },
  { code: "US", name: "United States", dialCode: "+1", minDigits: 10, maxDigits: 10 },
  { code: "CA", name: "Canada", dialCode: "+1", minDigits: 10, maxDigits: 10 },
  { code: "IN", name: "India", dialCode: "+91", minDigits: 10, maxDigits: 10 },
  { code: "AE", name: "United Arab Emirates", dialCode: "+971", minDigits: 8, maxDigits: 9 },
  { code: "DE", name: "Germany", dialCode: "+49", minDigits: 7, maxDigits: 12 },
  { code: "FR", name: "France", dialCode: "+33", minDigits: 9, maxDigits: 9 },
  { code: "ES", name: "Spain", dialCode: "+34", minDigits: 9, maxDigits: 9 },
  { code: "SG", name: "Singapore", dialCode: "+65", minDigits: 8, maxDigits: 8 },
  { code: "AU", name: "Australia", dialCode: "+61", minDigits: 9, maxDigits: 9 },
  { code: "BR", name: "Brazil", dialCode: "+55", minDigits: 10, maxDigits: 11 },
  { code: "NG", name: "Nigeria", dialCode: "+234", minDigits: 8, maxDigits: 11 },
  { code: "ZA", name: "South Africa", dialCode: "+27", minDigits: 9, maxDigits: 9 },
];

export function findCountryByName(name: string): CountryOption | undefined {
  return COUNTRY_OPTIONS.find(
    (c) => c.name.toLowerCase() === name.trim().toLowerCase()
  );
}

export function validatePhoneForCountry(
  phone: string,
  countryName: string
): string | null {
  const trimmed = phone.trim();
  if (!trimmed) return null;
  const digits = trimmed.replace(/\D/g, "");
  const match = findCountryByName(countryName);
  const min = match?.minDigits ?? 6;
  const max = match?.maxDigits ?? 15;
  if (digits.length < min || digits.length > max) {
    return min === max
      ? `Phone number for ${countryName} must be ${min} digits.`
      : `Phone number for ${countryName} must be ${min}-${max} digits.`;
  }
  return null;
}
