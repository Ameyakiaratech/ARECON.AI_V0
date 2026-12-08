import "../styles/site.css";
import "../styles/public.css";
import "../styles/brand.css";
import "../styles/problems.css";
import "../styles/solutions.css";
import "../styles/brand-video.css";
import "../styles/testimonials.css";
import "../styles/faq.css";
import { mountPage } from "../shared/mountPage";
import { HomePage } from "../pages/home/HomePage";

mountPage("home", <HomePage />);
