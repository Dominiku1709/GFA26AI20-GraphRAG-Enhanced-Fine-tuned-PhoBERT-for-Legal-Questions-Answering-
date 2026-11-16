import { QueryClient } from "@tanstack/react-query";

import { ApiError } from "./errors";

// PRD_FRONTEND 10.2: no retry on 4xx.
export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: (failures, error) => !(error instanceof ApiError && error.status < 500) && failures < 3,
    },
  },
});
