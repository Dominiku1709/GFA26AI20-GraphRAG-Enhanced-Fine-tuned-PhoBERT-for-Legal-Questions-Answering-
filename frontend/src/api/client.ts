// Typed API client (PRD_FRONTEND 10.2): Bearer + X-Request-Id on every request, ApiError from ErrorResponse.
import createClient from "openapi-fetch";

import { useAuthStore } from "@/stores/auth";

import type { paths } from "./schema";
import { toApiError } from "./errors";

const AUTH_ENDPOINTS = /\/auth\/(login|register)$/;

export const api = createClient<paths>({ baseUrl: import.meta.env.VITE_API_BASE_URL ?? "/api/v1" });

api.use({
  onRequest({ request }) {
    const token = useAuthStore.getState().session?.token;
    if (token) request.headers.set("Authorization", `Bearer ${token}`);
    request.headers.set("X-Request-Id", crypto.randomUUID());
    return request;
  },
  async onResponse({ request, response }) {
    if (response.ok) return response;
    const error = await toApiError(response);
    // 401 outside login/register = token missing, wrong or expired (PRD_FRONTEND 10.2, 10.3).
    if (error.status === 401 && !AUTH_ENDPOINTS.test(new URL(request.url).pathname)) {
      useAuthStore.getState().logout({ expired: true });
    }
    throw error;
  },
});
