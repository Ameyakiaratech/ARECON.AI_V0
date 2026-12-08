/* Contains a render error to one page. Without this, a bad route parameter would blank the whole workspace. */
import { Component, type ErrorInfo, type ReactNode } from "react";

interface RouteBoundaryProps {
  children: ReactNode;
}

interface RouteBoundaryState {
  failed: boolean;
}

export class RouteBoundary extends Component<RouteBoundaryProps, RouteBoundaryState> {
  state: RouteBoundaryState = { failed: false };

  static getDerivedStateFromError(): RouteBoundaryState {
    return { failed: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error("Workspace page failed to render", error, info.componentStack);
  }

  render(): ReactNode {
    if (this.state.failed) {
      return (
        <div className="panel">
          <p>This page could not be shown. Check the link, or go back to the start page.</p>
          <a className="btn btn--ghost" href="#/start">
            Back to start
          </a>
        </div>
      );
    }
    return this.props.children;
  }
}
