import "../styles/site.css";
import "../styles/public.css";
import "../styles/brand.css";
import "../styles/subscription-page.css";
import { mountPage } from "../shared/mountPage";
import { SubscriptionPage } from "../pages/subscription/SubscriptionPage";

mountPage("subscription", <SubscriptionPage />);
