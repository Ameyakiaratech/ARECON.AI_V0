import "../styles/site.css";
import "../styles/public.css";
import "../styles/brand.css";
import "../styles/workflow-page.css";
import { mountPage } from "../shared/mountPage";
import { WorkflowPage } from "../pages/workflow/WorkflowPage";

mountPage("workflow", <WorkflowPage />);
