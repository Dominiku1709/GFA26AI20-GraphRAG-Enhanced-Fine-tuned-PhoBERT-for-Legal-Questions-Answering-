import { useSyncExternalStore } from "react";

function subscribe(onChange: () => void) {
  window.addEventListener("online", onChange);
  window.addEventListener("offline", onChange);
  return () => {
    window.removeEventListener("online", onChange);
    window.removeEventListener("offline", onChange);
  };
}

/** PRD_FRONTEND 9.10: banner at the top while `navigator.onLine` is false. */
export function OfflineBanner() {
  const online = useSyncExternalStore(subscribe, () => navigator.onLine);
  if (online) return null;
  return (
    <div
      role="alert"
      className="fixed inset-x-0 top-0 z-[60] border-b border-danger-border bg-danger-soft px-4 py-2 text-center text-base font-semibold text-danger-fg"
    >
      Mất kết nối mạng.
    </div>
  );
}
