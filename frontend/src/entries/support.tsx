import "../styles/site.css";
import "../styles/public.css";
import "../styles/brand.css";
import "../styles/inner-pages.css";
import "../styles/support-page.css";
import { mountPage } from "../shared/mountPage";
import { SupportPage } from "../pages/support/SupportPage";

mountPage("support", <SupportPage />);
