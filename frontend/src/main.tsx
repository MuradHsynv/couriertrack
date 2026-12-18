import { lazy, Suspense, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  HashRouter,
  NavLink,
  Routes,
  Route,
  Navigate,
  useLocation,
  Link,
} from "react-router-dom";
import { QueryClientProvider, useIsFetching } from "@tanstack/react-query";
import {
  Package,
  Menu,
  MapPin,
  ClipboardList,
  ChartColumn,
  Bell,
  UserRound,
  UsersRound,
  ChevronLeft,
  RefreshCw,
  Sun,
  Moon,
  X,
} from "lucide-react";
import { queryClient } from "./api";
import { SessionGate, Logout, type Profile } from "./Session";
import "@fontsource-variable/inter";
import "./style.css";

const Orders = lazy(() => import("./Orders"));
const Couriers = lazy(() => import("./Couriers"));
const Tracking = lazy(() => import("./Tracking"));
const DispatchMap = lazy(() => import("./DispatchMap"));
const CourierMobile = lazy(() => import("./CourierMobile"));
const Inbox = lazy(() => import("./Inbox"));
const Users = lazy(() => import("./Users"));
const Reports = lazy(() => import("./Reports"));
const commonPages = [
  ["/orders", "Orders", ClipboardList, Orders],
  ["/couriers", "Couriers", UserRound, Couriers],
  ["/map", "Dispatch map", MapPin, DispatchMap],
  ["/track", "Track parcel", Package, Tracking],
] as const;
function Workspace({ user }: { user: Profile | null }) {
  const staffPages =
    user && user.role !== "courier"
      ? [
          ...commonPages,
          ["/notifications", "Notifications", Bell, Inbox] as const,
          ...(import.meta.env.VITE_REPORTS === "true"
            ? [["/reports", "Reports", ChartColumn, Reports] as const]
            : []),
        ]
      : commonPages;
  const pages =
    user?.role === "admin"
      ? [
          ...staffPages,
          ["/users", "Staff accounts", UsersRound, Users] as const,
        ]
      : staffPages;
  const [closed, setClosed] = useState(false);
  const [open, setOpen] = useState(false);
  const [dark, setDark] = useState(
    () => localStorage.getItem("theme") === "dark",
  );
  const { pathname } = useLocation();
  const busy = useIsFetching();
  const active = pages.find(([path]) => path === pathname);
  if (user?.role === "courier")
    return (
      <Suspense fallback={<p role="status">Loading deliveries…</p>}>
        <CourierMobile user={user} />
      </Suspense>
    );
  return (
    <div
      className={
        "app" +
        (dark ? " dark" : "") +
        (closed ? " collapsed" : "") +
        (open ? " expanded" : "")
      }
      onKeyDown={(e) => {
        if (e.key === "Escape") setOpen(false);
      }}
    >
      {open && (
        <button
          aria-label="Dismiss navigation"
          className="scrim"
          onClick={() => setOpen(false)}
        />
      )}
      <aside>
        <div className="brand">
          <Package />
          <span>CourierTrack</span>
          <button
            className="icon collapseNav"
            aria-label="Collapse navigation"
            onClick={() => setClosed(true)}
          >
            <ChevronLeft />
          </button>
          <button
            className="icon closeNav"
            aria-label="Close navigation"
            onClick={() => setOpen(false)}
          >
            <X />
          </button>
        </div>
        <nav>
          {pages.map(([path, label, Icon]) => (
            <NavLink
              key={path}
              to={path}
              title={label}
              aria-label={label}
              onClick={() => setOpen(false)}
            >
              <Icon />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
        <button
          className="theme"
          role="switch"
          aria-label="Dark mode"
          aria-checked={dark}
          onClick={() => {
            setDark(!dark);
            localStorage.setItem("theme", !dark ? "dark" : "light");
          }}
        >
          {dark ? <Sun /> : <Moon />}
          <span>Dark mode</span>
          <i />
        </button>
      </aside>
      <main>
        <div className="toolbar">
          <button
            className="icon plain"
            aria-label="Toggle navigation"
            onClick={() =>
              matchMedia("(max-width: 800px)").matches
                ? setOpen(!open)
                : setClosed(!closed)
            }
          >
            <Menu />
          </button>
          <span>Workspace</span>
          <span>/</span>
          <strong>{active?.[1]}</strong>
          <button
            aria-label="Refresh data"
            className="icon ml-auto"
            onClick={() => void queryClient.refetchQueries({ type: "active" })}
          >
            <RefreshCw className={busy ? "animate-spin" : ""} />
          </button>
          {user && <Logout user={user} />}
        </div>
        <div className="content">
          <Suspense fallback={<p role="status">Loading workspace…</p>}>
            <Routes>
              {pages.map(([path, , , Screen]) => (
                <Route key={path} path={path} element={<Screen />} />
              ))}
              <Route path="*" element={<Navigate to="/orders" replace />} />
            </Routes>
          </Suspense>
        </div>
      </main>
    </div>
  );
}
function App() {
  const { pathname } = useLocation();
  if (pathname === "/track")
    return (
      <div className="app publicPortal">
        <div className="publicNav">
          <div className="brand">
            <Package />
            CourierTrack
          </div>
          <Link to="/orders">Staff workspace</Link>
        </div>
        <Suspense fallback={<p role="status">Loading tracking…</p>}>
          <Tracking />
        </Suspense>
      </div>
    );
  return (
    <SessionGate>
      {(user) => <Workspace key={user?.id ?? "demo"} user={user} />}
    </SessionGate>
  );
}
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={queryClient}>
    <HashRouter>
      <App />
    </HashRouter>
  </QueryClientProvider>,
);
