import { X } from "lucide-react";
import { Outlet, useLocation } from "react-router-dom";
import { ROUTES } from "../../constants/routes";
import { useAppStore } from "../../stores/useAppStore";
import { PageTransition } from "../animations/PageTransition";
import { BrandLogo, CamelMark } from "../common/BrandLogo";
import { MobileNavigation } from "../navigation/MobileNavigation";
import { SidebarNav } from "../navigation/SidebarNav";
import { TopBar } from "../navigation/TopBar";

export function AppShell() {
  const { sidebarOpen, setSidebarOpen, sidebarCollapsed } = useAppStore();
  const { pathname } = useLocation();

  return (
    <div className="flex min-h-screen bg-obsidian text-white">
      {/* Desktop Collapsible Sidebar */}
      <aside
        aria-label="Primary sidebar"
        className={`hidden shrink-0 border-r border-borderSubtle bg-obsidianSecondary transition-[width] duration-300 ease-out lg:flex lg:flex-col ${
          sidebarCollapsed ? "w-[72px]" : "w-64"
        }`}
      >
        <div
          className={`flex h-14 items-center border-b border-borderSubtle ${
            sidebarCollapsed ? "justify-center px-2" : "px-4"
          }`}
        >
          {sidebarCollapsed ? (
            <CamelMark className="h-7 w-7" />
          ) : (
            <BrandLogo to={ROUTES.DASHBOARD} />
          )}
        </div>
        <div className="flex-1 overflow-y-auto">
          <SidebarNav collapsed={sidebarCollapsed} />
        </div>
      </aside>

      {/* Mobile Navigation Drawer */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/70 backdrop-blur-sm"
            onClick={() => setSidebarOpen(false)}
            aria-hidden="true"
          />
          <aside
            aria-label="Mobile navigation drawer"
            className="relative z-10 flex w-72 flex-col border-r border-borderSubtle bg-obsidianSecondary shadow-2xl"
          >
            <div className="flex h-14 items-center justify-between border-b border-borderSubtle px-4">
              <BrandLogo to={ROUTES.DASHBOARD} />
              <button
                type="button"
                aria-label="Close navigation drawer"
                onClick={() => setSidebarOpen(false)}
                className="rounded-lg p-1.5 text-textSecondary hover:bg-obsidianCard hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="flex-1 overflow-y-auto">
              <SidebarNav onNavigate={() => setSidebarOpen(false)} />
            </div>
          </aside>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col pb-16 lg:pb-0">
        <TopBar />
        <main className="flex-1 bg-obsidian p-4 lg:p-6">
          <PageTransition routeKey={pathname}>
            <Outlet />
          </PageTransition>
        </main>
      </div>

      <MobileNavigation />
    </div>
  );
}

export { AppShell as AppLayout };
