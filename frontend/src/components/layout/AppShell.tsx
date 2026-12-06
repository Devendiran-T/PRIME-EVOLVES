import { Outlet } from "react-router-dom";
import { useAppStore } from "../../stores/useAppStore";
import { BrandLogo } from "../common/BrandLogo";
import { SidebarNav } from "../navigation/SidebarNav";
import { TopBar } from "../navigation/TopBar";

export function AppShell() {
  const sidebarOpen = useAppStore((s) => s.sidebarOpen);

  return (
    <div className="flex min-h-screen bg-canvas text-slate-100">
      <aside
        className={`${
          sidebarOpen ? "block" : "hidden"
        } w-64 shrink-0 border-r border-borderSubtle bg-surface lg:block`}
      >
        <div className="flex h-14 items-center border-b border-borderSubtle px-4">
          <BrandLogo />
        </div>
        <SidebarNav />
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <TopBar />
        <main className="flex-1 p-4 lg:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
