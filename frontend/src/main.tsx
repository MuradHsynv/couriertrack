import { useTranslation, LanguagePicker, LanguageProvider } from "./Language";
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
import { QueryClientProvider } from "@tanstack/react-query";
import {
  Package,
  ChevronsRight,
  Menu,
  MapPin,
  ClipboardList,
  ChartColumn,
  Bell,
  UserRound,
  UsersRound,
  Sun,
  Moon,
  X,
} from "lucide-react";
import { queryClient } from "./api";
import { SessionGate, Logout, type Profile } from "./Session";
import "@fontsource-variable/ibm-plex-sans";
import "@fontsource/ibm-plex-mono/500.css";
import "./style.css";
import "./dispatch.css";
import "./select.css";
import "./language.css";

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
  ["/tracking", "Track parcel", Package, Tracking],
] as const;
function Workspace({ user }: { user: Profile | null }) {
  const { t } = useTranslation();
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
  const active = pages.find(([path]) => path === pathname);
  if (user?.role === "courier")
    return (
      <Suspense fallback={<p role="status">{t("Loading deliveries…")}</p>}>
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
          aria-label={t("Dismiss navigation")}
          className="scrim"
          onClick={() => setOpen(false)}
        />
      )}
      <aside id="navigation">
        <div className="brand">
          <ChevronsRight />
          <span>CourierTrack</span>
          <button
            className="icon closeNav"
            aria-label={t("Close navigation")}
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
              title={t(label)}
              aria-label={t(label)}
              onClick={() => setOpen(false)}
            >
              <Icon />
              <span>{t(label)}</span>
            </NavLink>
          ))}
        </nav>
        {user && (
          <div className="operator">
            <UserRound size={20} />
            <span>
              {user.login}
              <small>
                {user.role === "admin" ? t("Administrator") : t("Dispatcher")}
              </small>
            </span>
            <Logout user={user} />
          </div>
        )}
        <button
          className="theme"
          role="switch"
          aria-label={t("Dark mode")}
          aria-checked={dark}
          onClick={() => {
            setDark(!dark);
            localStorage.setItem("theme", !dark ? "dark" : "light");
          }}
        >
          {dark ? <Sun /> : <Moon />}
          <span>{t("Dark mode")}</span>
          <i />
        </button>
      </aside>
      <main>
        <div className="toolbar">
          <button
            className="icon plain"
            aria-label={t("Toggle navigation")}
            aria-controls="navigation"
            onClick={() =>
              matchMedia("(max-width: 800px)").matches
                ? setOpen(!open)
                : setClosed(!closed)
            }
          >
            <Menu />
          </button>
          <span>{t("Dispatch")}</span>
          <span>/</span>
          <strong>{active && t(active[1])}</strong>
          <LanguagePicker />
          {user && (
            <div className="mobileLogout">
              <Logout user={user} />
            </div>
          )}
        </div>
        <div className="content">
          <Suspense fallback={<p role="status">{t("Loading workspace…")}</p>}>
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
  const { t } = useTranslation();
  const { pathname } = useLocation();
  if (pathname === "/track")
    return (
      <div className="app publicPortal">
        <div className="publicNav">
          <div className="brand">
            <ChevronsRight />
            CourierTrack
          </div>
          <LanguagePicker />
          <Link to="/orders">{t("Staff workspace")}</Link>
        </div>
        <Suspense fallback={<p role="status">{t("Loading tracking…")}</p>}>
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
      <LanguageProvider>
        <App />
      </LanguageProvider>
    </HashRouter>
  </QueryClientProvider>,
);
