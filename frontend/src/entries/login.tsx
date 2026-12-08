import "../styles/site.css";
import "../styles/public.css";
import "../styles/brand.css";
import "../styles/login-page.css";
import { mountPage } from "../shared/mountPage";
import { LoginPage } from "../pages/auth/LoginPage";

mountPage("login", <LoginPage />);
