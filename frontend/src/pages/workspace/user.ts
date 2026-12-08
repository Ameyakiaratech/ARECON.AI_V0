/* The signed-in user, read from the session token, and the role rules the workspace applies.
   The API enforces the same rules; these checks only decide what the screen offers. */
import { createContext, useContext } from "react";
import { claimsOf, getToken } from "../../shared/session";
import type { Project } from "./types";

export interface WorkspaceUser {
  sub: string;
  role: string;
}

/** Returns the user from the stored token, or null when there is no decodable token with a role. */
export function readWorkspaceUser(): WorkspaceUser | null {
  const token = getToken();
  if (!token) return null;
  const claims = claimsOf(token);
  if (!claims || !claims.role) return null;
  return { sub: claims.sub ?? "", role: claims.role };
}

export const UserContext = createContext<WorkspaceUser | null>(null);

export function useWorkspaceUser(): WorkspaceUser {
  const user = useContext(UserContext);
  if (!user) throw new Error("useWorkspaceUser must be used inside the workspace.");
  return user;
}

/** Reviewers and admins see answers and approve tenders. */
export function canReview(user: WorkspaceUser): boolean {
  return user.role === "reviewer" || user.role === "admin";
}

/** Reviewers only review, so they do not see the create actions. */
export function canCreate(user: WorkspaceUser): boolean {
  return user.role !== "reviewer";
}

/** Admins can change any project; analysts only their own. */
export function canChangeProject(user: WorkspaceUser, project: Project): boolean {
  return user.role === "admin" || (user.role === "analyst" && project.created_by === user.sub);
}

export function roleLabel(role: string): string {
  return role.charAt(0).toUpperCase() + role.slice(1);
}
