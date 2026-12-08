import "../styles/site.css";
import "../styles/public.css";
import "../styles/brand.css";
import "../styles/inner-pages.css";
import "../styles/solutions-page.css";
import "../styles/solutions-visuals.css";
import { mountPage } from "../shared/mountPage";
import { SolutionsPage } from "../pages/solutions/SolutionsPage";

mountPage("solutions", <SolutionsPage />);
