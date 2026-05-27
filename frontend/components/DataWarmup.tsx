"use client";

import { useEffect } from "react";

import { warmFrontendData } from "@/lib/api";

export function DataWarmup() {
  useEffect(() => {
    warmFrontendData();
  }, []);

  return null;
}
