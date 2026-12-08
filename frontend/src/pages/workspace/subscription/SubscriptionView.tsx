/* Subscription (#/subscription): the shared plans section in workspace mode. */
import { PlansSection } from "../../../shared/plans/PlansSection";
import { ViewHeader } from "../shared/ViewHeader";

export function SubscriptionView() {
  return (
    <>
      <ViewHeader
        eyebrow="Subscription"
        title="Subscription plans"
        lead="Compare the Basic, Professional and Enterprise plans, and see which one suits your bid team."
      />
      <div id="plansRoot">
        <PlansSection mode="workspace" />
      </div>
    </>
  );
}
