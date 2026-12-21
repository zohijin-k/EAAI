export const countryNames: Record<string, [string, string]> = {
  "United States": ["미국", "🇺🇸"],
  Vietnam: ["베트남", "🇻🇳"],
  Japan: ["일본", "🇯🇵"],
  Germany: ["독일", "🇩🇪"],
  "United Arab Emirates": ["아랍에미리트", "🇦🇪"],
};
export const labelOf = (country: string) => countryNames[country]?.[0] ?? country;
export const flagOf = (country: string) => countryNames[country]?.[1] ?? "";
