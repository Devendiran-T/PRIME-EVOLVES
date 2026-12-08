import { useEffect } from "react";
import { RouterProvider } from "react-router-dom";
import { ToastNotificationViewport } from "../components/common/ToastNotification";
import { accountService } from "../services/accountService";
import { authService } from "../services/authService";
import { useAuthStore } from "../stores/useAuthStore";
import { AppProviders } from "./providers/AppProviders";
import { router } from "./router";

function AuthBootstrap() {
  const { setAccessToken, setUser, setActiveAccount, clearAuth, setInitializing } =
    useAuthStore();

  useEffect(() => {
    let active = true;
    authService
      .refresh()
      .then(async (tokenResp) => {
        if (!active) return;
        setAccessToken(tokenResp.access_token);
        const me = await authService.getMe();
        if (!active) return;
        setUser(me);
        try {
          const activeAcc = await accountService.getActiveAccount();
          if (active) setActiveAccount(activeAcc);
        } catch {
          if (active) setActiveAccount(null);
        }
        if (active) setInitializing(false);
      })
      .catch(() => {
        if (active) clearAuth();
      });

    return () => {
      active = false;
    };
  }, [setAccessToken, setUser, setActiveAccount, clearAuth, setInitializing]);

  return null;
}

export function App() {
  return (
    <AppProviders>
      <AuthBootstrap />
      <RouterProvider router={router} />
      <ToastNotificationViewport />
    </AppProviders>
  );
}
