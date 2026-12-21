import "@fontsource/cormorant-garamond/500.css";
import "@fontsource/cormorant-garamond/500-italic.css";
import "@fontsource/cormorant-garamond/600.css";
import "@fontsource/cormorant-garamond/700.css";
import "@fontsource/be-vietnam-pro/400.css";
import "@fontsource/be-vietnam-pro/400-italic.css";
import "@fontsource/be-vietnam-pro/500.css";
import "@fontsource/be-vietnam-pro/600.css";
import "@fontsource/be-vietnam-pro/700.css";
import "@fontsource/ibm-plex-mono/400.css";
import "@fontsource/ibm-plex-mono/500.css";
import "@/styles/index.css";

import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { RouterProvider } from "react-router/dom";

import { Providers } from "@/app/providers";
import { router } from "@/app/router";

// FD17/FD18: MSW only when VITE_API_MOCK=msw (npm run dev:mock); the static condition keeps it out of the build.
async function enableMocking() {
  if (import.meta.env.VITE_API_MOCK === "msw") {
    const [{ worker }, { ScenarioPanel }] = await Promise.all([
      import("./mocks/browser"),
      import("./mocks/ScenarioPanel"),
    ]);
    // Everything under /api/v1 has a handler (unknown paths get the contract 404); the rest is page/asset loads.
    await worker.start({ onUnhandledFrame: "bypass" });
    const host = document.body.appendChild(document.createElement("div"));
    createRoot(host).render(<ScenarioPanel />);
  }
}

void enableMocking().then(() =>
  createRoot(document.getElementById("root")!).render(
    <StrictMode>
      <Providers>
        <RouterProvider router={router} />
      </Providers>
    </StrictMode>,
  ),
);
