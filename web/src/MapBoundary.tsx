import { Component, type ReactNode } from "react";

/**
 * Keeps the rest of the page working when the map can't load, for example on a browser
 * without WebGL2. Without this, React removes the whole page. Only a class can catch errors.
 */
export class MapBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <div className="map map-failed">
        <p>The map couldn’t load. Choose a route from the list to see its buses.</p>
      </div>
    );
  }
}
