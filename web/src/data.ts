// The shape of what the Python server sends, and the hook that keeps it fresh.
import { useEffect, useState } from "react";

export type Status = "late" | "on time" | "ahead";

export interface Bus {
  id: string;
  route: string;
  route_name: string;
  next_stop: string;
  delay_seconds: number;
  status: Status;
  lat: number;
  lon: number;
}

export interface Route {
  route: string;
  name: string;
  delay_seconds: number;
  buses: number;
  late: number;
}

export interface OftenLate {
  route: string;
  name: string;
  late_percent: number;
}

export interface Snapshot {
  updated_at: number;
  buses: Bus[];
  routes: Route[];
  often_late: OftenLate[];
  summary: { text: string; data_from: number } | null;
}

const REFRESH_MS = 15_000;
const LATE_SECONDS = 5 * 60; // the same limit as latebus/delays.py
const RETRY_MS = 3_000; // while the server is still loading its first data

export function useSnapshot() {
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);
  const [failed, setFailed] = useState(false);
  const [now, setNow] = useState(Date.now); // so the page notices when its data gets old

  useEffect(() => {
    let stopped = false;
    let retry: ReturnType<typeof setTimeout>;
    async function load() {
      if (document.hidden) return; // don't use data while the tab is in the background
      setNow(Date.now());
      try {
        const response = await fetch("/api/buses");
        if (response.status === 503) {
          if (!stopped) retry = setTimeout(load, RETRY_MS);
          return;
        }
        if (!response.ok) throw new Error(`Server answered ${response.status}`);
        const next: Snapshot = await response.json();
        if (stopped) return;
        setSnapshot(next);
        setFailed(false);
      } catch {
        if (!stopped) setFailed(true);
      }
    }
    load();
    const timer = setInterval(load, REFRESH_MS);
    document.addEventListener("visibilitychange", load);
    return () => {
      stopped = true;
      clearInterval(timer);
      clearTimeout(retry);
      document.removeEventListener("visibilitychange", load);
    };
  }, []);

  return { snapshot, failed, now };
}

export function clock(seconds: number) {
  return new Date(seconds * 1000).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
}

export function isLate(seconds: number) {
  return seconds > LATE_SECONDS;
}

/** "Late" is only for buses past the limit. A smaller delay is "behind". */
export function describeDelay(seconds: number) {
  const minutes = Math.round(Math.abs(seconds) / 60);
  if (minutes === 0) return "on time";
  if (seconds < 0) return `${minutes} min ahead`;
  return `${minutes} min ${isLate(seconds) ? "late" : "behind"}`;
}
