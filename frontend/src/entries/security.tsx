import "../styles/site.css";
import "../styles/public.css";
import "../styles/brand.css";
import "../styles/security-page.css";
import { mountPage } from "../shared/mountPage";
import { SecurityPage } from "../pages/security/SecurityPage";

mountPage("security", <SecurityPage />);
