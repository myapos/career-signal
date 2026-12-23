import type { Provider } from "@/api/types/responses";
import { listingText, providerName } from "@/shared/utils/display";
import { jobFilterLabels } from "@/features/jobs/utils/jobQuery";
import type { JobQuery } from "@/features/jobs/types/jobQuery";

export function jobFilterDescription(query: JobQuery, providers?: Provider[]) {
  return (Object.keys(jobFilterLabels) as (keyof JobQuery)[])
    .filter((key) => query[key])
    .map((key) => {
      const value = query[key];
      const formatted =
        key === "provider"
          ? providerName(value, providers)
          : key === "observed_within_days"
            ? `${value} ${value === "1" ? "day" : "days"}`
            : (["company", "role"] as string[]).includes(key)
              ? listingText(value)
              : value.replaceAll("_", " ");
      return { key, label: jobFilterLabels[key], value: formatted };
    });
}
