import { lazy, Suspense, useEffect, useMemo, useState } from "react";
import { type Bus, type Route, type Status, clock, describeDelay, isLate, useSnapshot } from "./data";
import { MapBoundary } from "./MapBoundary";

// The map library is large, so the page shows its text first and loads the map after
const BusMap = lazy(() => import("./BusMap"));

const STATUSES: { status: Status; label: string }[] = [
  { status: "late", label: "late" },
  { status: "on time", label: "on time" },
  { status: "ahead", label: "ahead" },
];

const PLACEHOLDER_ROWS = [1, 2, 3, 4, 5, 6];

function matches(route: Route, search: string) {
  return `${route.route} ${route.name}`.toLowerCase().includes(search.trim().toLowerCase());
}

/** The route in the web address, like ?route=20, so a route can be bookmarked or shared. */
function routeInAddress() {
  return new URLSearchParams(window.location.search).get("route");
}

/** The chosen route's buses in words, for anyone who can't use the map. */
function RouteBuses({ buses }: { buses: Bus[] }) {
  return (
    <ul className="route-buses">
      {[...buses]
        .sort((a, b) => b.delay_seconds - a.delay_seconds)
        .map((bus) => (
          <li key={bus.id}>
            <span>Next stop: {bus.next_stop}</span>
            <span className="delay" data-late={isLate(bus.delay_seconds)}>
              {describeDelay(bus.delay_seconds)}
            </span>
          </li>
        ))}
    </ul>
  );
}

export function App() {
  const { snapshot, failed, now } = useSnapshot();
  const [search, setSearch] = useState("");
  const [selected, setSelected] = useState(routeInAddress);

  const buses = useMemo(
    () => (snapshot?.buses ?? []).filter((bus) => !selected || bus.route === selected),
    [snapshot, selected],
  );
  const routes = (snapshot?.routes ?? [])
    .filter((route) => matches(route, search))
    .sort((a, b) => Number(b.route === search.trim()) - Number(a.route === search.trim()));
  const selectedRoute = snapshot?.routes.find((route) => route.route === selected);
  const count = (status: Status) => buses.filter((bus) => bus.status === status).length;

  useEffect(() => {
    const followAddress = () => setSelected(routeInAddress()); // the Back and Forward buttons
    window.addEventListener("popstate", followAddress);
    return () => window.removeEventListener("popstate", followAddress);
  }, []);

  function select(route: string | null) {
    setSelected(route);
    window.history.pushState(null, "", route ? `?route=${encodeURIComponent(route)}` : "/");
    window.scrollTo({ top: 0 }); // on phones the map is above the list, so bring it back into view
  }

  const updated = snapshot && new Date(snapshot.updated_at * 1000);
  const minutesOld = updated ? Math.floor((now - updated.getTime()) / 60_000) : 0;
  const stale = snapshot !== null && (minutesOld >= 5 || failed);

  return (
    <div className="app">
      <main className="panel">
        <header>
          <h1 translate="no">LateBus ATX</h1>
          <p className="summary" aria-live="polite">
            {!snapshot && !failed && "Finding Austin's buses…"}
            {!snapshot && failed && "Can't reach the bus data. Trying again every 15 seconds."}
            {snapshot &&
              buses.length === 0 &&
              (selected
                ? `No buses are running on route ${selected} right now.`
                : "No buses are on a route right now.")}
            {selectedRoute && buses.length === 1 && (
              <>
                The only bus on route {selectedRoute.route}{" "}
                {count("late") === 1 ? <strong>is running late.</strong> : "isn’t running late."}
              </>
            )}
            {snapshot && buses.length > 0 && !(selectedRoute && buses.length === 1) && (
              <>
                <strong>{count("late")}</strong> of {buses.length} buses{" "}
                {selectedRoute ? `on route ${selectedRoute.route}` : "in Austin"} are running late.
              </>
            )}
          </p>
          {stale && (
            <p className="stale" role="status">
              {minutesOld >= 5 ? `This is from ${minutesOld} minutes ago.` : "Can't reach the bus data."}{" "}
              Trying to update…
            </p>
          )}
          {snapshot?.summary && !selected && <p className="ai">{snapshot.summary.text}</p>}
        </header>

        <ul className="legend" aria-label="Map colors">
          {STATUSES.map(({ status, label }) => (
            <li key={status} data-status={status}>
              {snapshot ? count(status) : "–"} {label}
            </li>
          ))}
        </ul>

        <div className="search">
          <label htmlFor="search">Find your route</label>
          <input
            id="search"
            type="search"
            name="route"
            autoComplete="off"
            placeholder="Number or name, like 7 or Duval…"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </div>

        <section aria-labelledby="routes-title">
          <div className="section-head">
            <h2 id="routes-title">Routes, most delayed first</h2>
            {selected && (
              <button type="button" className="clear" onClick={() => select(null)}>
                Show all buses
              </button>
            )}
          </div>
          {snapshot && routes.length === 0 && (
            <p className="empty">
              {search ? `No route running now matches “${search}”.` : "No routes to show right now."}
            </p>
          )}
          {!snapshot && !failed && (
            <ul className="loading" aria-hidden="true">
              {PLACEHOLDER_ROWS.map((row) => (
                <li key={row} />
              ))}
            </ul>
          )}
          <ul className="routes">
            {routes.map((route) => (
              <li key={route.route}>
                <button
                  type="button"
                  aria-pressed={route.route === selected}
                  onClick={() => select(route.route === selected ? null : route.route)}
                >
                  <span className="number">{route.route}</span>
                  <span className="name">
                    {route.name}
                    <small>
                      {route.buses} {route.buses === 1 ? "bus" : "buses"}
                      {route.late > 0 && (
                        <>
                          , <b>{route.late} late</b>
                        </>
                      )}
                    </small>
                  </span>
                  <span className="delay">
                    <span data-late={isLate(route.delay_seconds)}>
                      {describeDelay(route.delay_seconds)}
                    </span>
                    {route.buses > 1 && <small>typical bus</small>}
                  </span>
                </button>
                {route.route === selected && <RouteBuses buses={buses} />}
              </li>
            ))}
          </ul>
        </section>

        {snapshot && snapshot.often_late.length > 0 && (
          <section aria-labelledby="week-title">
            <h2 id="week-title">Most often late, past 7 days</h2>
            <ul className="week">
              {snapshot.often_late.map((route) => (
                <li key={route.route}>
                  <span className="number">{route.route}</span>
                  <span className="name">{route.name}</span>
                  <span className="delay">late {route.late_percent}% of checks</span>
                </li>
              ))}
            </ul>
          </section>
        )}

        <footer>
          {updated && (
            <p>Bus data from {clock(snapshot.updated_at)}</p>
          )}
          <p>
            Late means more than 5 minutes behind at the next stop with an official time. Ahead
            means the bus may reach the next stop over a minute early. A route's typical bus is
            the one in the middle, from most behind to most ahead. Uses{" "}
            <a href="https://data.texas.gov">CapMetro open data</a>. Not affiliated with CapMetro.
          </p>
        </footer>
      </main>
      <MapBoundary>
        <Suspense fallback={<div className="map" />}>
          <BusMap buses={buses} selected={selected} />
        </Suspense>
      </MapBoundary>
    </div>
  );
}
