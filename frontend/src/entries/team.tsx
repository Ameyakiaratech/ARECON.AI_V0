import "../styles/site.css";
import "../styles/public.css";
import "../styles/brand.css";
import "../styles/inner-pages.css";
import "../styles/team-page.css";
import { mountPage } from "../shared/mountPage";
import { TeamPage } from "../pages/team/TeamPage";

mountPage("team", <TeamPage />);
