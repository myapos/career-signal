import type { Job } from "@/api/types/responses";

export function publishedPay(job: Job, locale?: string) {
  const { salary_min, salary_max, salary_currency: currency, salary_period: period } = job;
  if (!currency || !period) return "";
  const min = salary_min == null ? null : Number(salary_min);
  const max = salary_max == null ? null : Number(salary_max);
  const number = new Intl.NumberFormat(locale, { maximumFractionDigits: 2 });
  const amount = min == null
    ? max == null ? "" : `Up to ${number.format(max)}`
    : max == null
      ? `From ${number.format(min)}`
      : min === max ? number.format(min) : `${number.format(min)}–${number.format(max)}`;
  return amount ? `${amount} ${currency} per ${period}` : "";
}
