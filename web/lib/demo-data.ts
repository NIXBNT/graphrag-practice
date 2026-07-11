import type { Persona } from "./types";

// Local-auth identities are development authentication configuration, not display data.
// Tenant, site and resource content is always loaded from the API bootstrap response.
export const personas: Persona[] = [
  { id: "steward", name: "Aisha Khan", initials: "AK", title: "Evidence steward", tenant: "Northstar Materials Research (Fictional)", site: "Authorised sites", capabilities: ["evidence:view", "evidence:upload", "audit:view"] },
  { id: "assessor", name: "Marcus Chen", initials: "MC", title: "Assessor", tenant: "Northstar Materials Research (Fictional)", site: "Authorised sites", capabilities: ["evidence:view", "workspace:manage", "assessment:run", "investigation:create", "report:generate", "audit:view"] },
  { id: "approver", name: "Priya Raman", initials: "PR", title: "Approver", tenant: "Northstar Materials Research (Fictional)", site: "Authorised sites", capabilities: ["evidence:view", "investigation:create", "report:approve", "audit:view"] },
  { id: "viewer", name: "Tom Nguyen", initials: "TN", title: "Demo viewer", tenant: "Northstar Materials Research (Fictional)", site: "Authorised sites", capabilities: ["evidence:view", "investigation:create"] },
  { id: "admin", name: "Platform operator", initials: "PO", title: "Global ADMIN", tenant: "No tenant context", site: "Explicit context required", isGlobalAdmin: true, capabilities: ["global:admin"] },
];
