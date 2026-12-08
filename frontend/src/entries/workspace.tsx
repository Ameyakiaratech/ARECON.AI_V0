/* Workspace entry (app.html). Styles load in the same order as the legacy page: site.css, then tour.css. */
import "../styles/site.css";
import "../styles/tour.css";
import "../styles/workspace-shell.css";
import { WorkspaceApp } from "../pages/workspace/WorkspaceApp";
import { mountPage } from "../shared/mountPage";

mountPage("app", <WorkspaceApp />);
