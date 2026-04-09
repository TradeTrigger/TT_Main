"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

const ROUTES_TO_PREFETCH = [
  "/dashboard",
  "/events",
  "/themes",
  "/replay",
  "/evaluation",
  "/admin"
];

export function RoutePrefetch() {
  const router = useRouter();

  useEffect(() => {
    ROUTES_TO_PREFETCH.forEach((route) => {
      router.prefetch(route);
    });
  }, [router]);

  return null;
}
