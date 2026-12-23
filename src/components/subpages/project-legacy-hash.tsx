"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

export function ProjectLegacyHash() {
  const router = useRouter();
  useEffect(() => {
    const redirectLegacyHash = () => {
      if (window.location.hash === "#hive-science") {
        router.replace("/experience#hive-science");
      }
    };
    redirectLegacyHash();
    window.addEventListener("hashchange", redirectLegacyHash);
    return () => window.removeEventListener("hashchange", redirectLegacyHash);
  }, [router]);
  return null;
}
