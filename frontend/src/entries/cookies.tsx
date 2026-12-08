import "../styles/site.css";
import "../styles/public.css";
import "../styles/brand.css";
import "../styles/inner-pages.css";
import { mountPage } from "../shared/mountPage";
import { LegalPage } from "../pages/legal/LegalPage";
import { COOKIES } from "../pages/legal/documents";

mountPage("cookies", <LegalPage document={COOKIES} />);
