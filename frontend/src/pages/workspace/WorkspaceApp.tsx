/* Workspace root. Redirects to sign-in when there is no session, then renders the shell, the routed view and the tour.
   The sidebar can be closed. The round + button at the bottom left opens and closes it. */
import { useEffect, useState } from "react";
import { usePreferences, updatePreferences } from "./preferences";
import { WorkspaceSidebar } from "./layout/WorkspaceSidebar";
import { RouteView } from "./router/RouteView";
import { UserContext, readWorkspaceUser } from "./user";
import { WorkspaceTour } from "./tour/WorkspaceTour";

export function WorkspaceApp() {
  const [user] = useState(readWorkspaceUser);
  const [tourReplay, setTourReplay] = useState(0);
  const { sidebarOpen } = usePreferences();

  useEffect(() => {
    if (!user) window.location.replace("/login.html");
  }, [user]);

  if (!user) return null;

  return (
    <UserContext.Provider value={user}>
      <div className={`app wsh-app${sidebarOpen ? "" : " is-collapsed"}`}>
        <WorkspaceSidebar onStartTour={() => setTourReplay((count) => count + 1)} />
        <main className="app__main">
          <div id="view" aria-live="polite">
            <RouteView />
          </div>
        </main>
      </div>
      <button
        type="button"
        className="wsh-toggle"
        aria-expanded={sidebarOpen}
        aria-controls="appNav"
        aria-label={sidebarOpen ? "Close sidebar" : "Open sidebar"}
        title={sidebarOpen ? "Close sidebar" : "Open sidebar"}
        onClick={() => updatePreferences({ sidebarOpen: !sidebarOpen })}
      >
        <span className="wsh-toggle__plus" aria-hidden="true" />
      </button>
      <WorkspaceTour replayRequest={tourReplay} />
    </UserContext.Provider>
  );
}
