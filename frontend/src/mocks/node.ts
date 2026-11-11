// For Vitest (PRD_FRONTEND 10.9.6): the same handlers, intercepted in Node.
import { setupServer } from "msw/node";

import { handlers } from "./handlers";

export const server = setupServer(...handlers);
