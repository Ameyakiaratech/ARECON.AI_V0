/* Shows the view for the current hash. Each hash gets a fresh view, so data loads again on every visit. */
import { Fragment, useEffect, type ReactNode } from "react";
import { BidQueryView } from "../bid-query/BidQueryView";
import { DashboardView } from "../dashboard/DashboardView";
import { FeedbackView } from "../feedback/FeedbackView";
import { PretenderListView } from "../pretender/PretenderListView";
import { PretenderNewView } from "../pretender/PretenderNewView";
import { PretenderProjectView } from "../pretender/PretenderProjectView";
import { SettingsView } from "../settings/SettingsView";
import { SubscriptionView } from "../subscription/SubscriptionView";
import { NewTenderView } from "../tenders/NewTenderView";
import { TenderDetailView } from "../tenders/TenderDetailView";
import { TenderListView } from "../tenders/TenderListView";
import { useWorkspaceUser } from "../user";
import { RouteBoundary } from "./RouteBoundary";
import { resolveRoute, type Route } from "./routes";
import { useHash } from "./useHash";

function renderRoute(route: Route): ReactNode {
  switch (route.kind) {
    case "dashboard":
      return <DashboardView />;
    case "tenders":
      return <TenderListView queueOnly={false} />;
    case "review":
      return <TenderListView queueOnly />;
    case "new":
      return <NewTenderView linkedProjectId={route.linkedProjectId} />;
    case "tender":
      return <TenderDetailView tenderId={route.tenderId} />;
    case "pretender":
      return <PretenderListView />;
    case "pretender-new":
      return <PretenderNewView />;
    case "pretender-project":
      return <PretenderProjectView projectId={route.projectId} />;
    case "subscription":
      return <SubscriptionView />;
    case "bid-query":
      return <BidQueryView />;
    case "feedback":
      return <FeedbackView />;
    case "settings":
      return <SettingsView section={route.section} />;
  }
}

export function RouteView() {
  const hash = useHash();
  const user = useWorkspaceUser();
  const { route, redirect } = resolveRoute(hash, user.role);

  useEffect(() => {
    if (redirect) window.location.hash = redirect;
  }, [hash, redirect]);

  if (!route) return null;
  return <Fragment key={hash}><RouteBoundary>{renderRoute(route)}</RouteBoundary></Fragment>;
}
