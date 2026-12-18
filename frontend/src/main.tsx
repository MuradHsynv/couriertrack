import { lazy, Suspense, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  HashRouter,
  NavLink,
  Routes,
  Route,
  Navigate,
  useLocation,
} from "react-router-dom";
import { QueryClientProvider, useIsFetching } from "@tanstack/react-query";
import {
  Package,
  Menu,
  ClipboardList,
  UserRound,
  ChevronLeft,
  RefreshCw,
  Sun,
  Moon,
  X,
  MapPinned,
} from "lucide-react";
import { queryClient } from "./api";
import { LanguagePicker, LanguageProvider, useTranslation } from "./Language";
import logo from "./couriertrack.svg";
import "@fontsource-variable/inter";
import "./style.css";
import "./select.css";

const Orders = lazy(() => import("./Orders"));
const Couriers = lazy(() => import("./Couriers"));
const Tracking = lazy(() => import("./Tracking"));
const DispatchMap = lazy(() => import("./DispatchMap"));
const pages = [
  ["/orders", "Orders", ClipboardList, Orders],
  ["/couriers", "Couriers", UserRound, Couriers],
  ["/map", "Dispatch map", MapPinned, DispatchMap],
  ["/track", "Track parcel", Package, Tracking],
] as const;
function Workspace() {
  const { t } = useTranslation();
  const [closed, setClosed] = useState(false);
  const [open, setOpen] = useState(false);
  const [dark, setDark] = useState(
    () => { try { return localStorage.getItem("theme") === "dark"; } catch { return false; } },
  );
  const { pathname } = useLocation();
  const busy = useIsFetching();
  const active = pages.find(([path]) => path === pathname);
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
      <aside id="workspace-navigation">
        <div className="brand">
          <img src={logo} alt="" />
          <span>CourierTrack</span>
          <button
            className="icon collapseNav"
            aria-label={t("Collapse navigation")}
            aria-controls="workspace-navigation"
            onClick={() => setClosed(true)}
          >
            <ChevronLeft />
          </button>
          <button
            className="icon closeNav"
            aria-label={t("Close navigation")}
            aria-controls="workspace-navigation"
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
        <button
          className="theme"
          role="switch"
          aria-label={t("Dark mode")}
          aria-checked={dark}
          onClick={() => {
            setDark(!dark);
            try { localStorage.setItem("theme", !dark ? "dark" : "light"); } catch { /* Session-only theme. */ }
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
            aria-controls="workspace-navigation"
            onClick={() =>
              matchMedia("(max-width: 800px)").matches
                ? setOpen(!open)
                : setClosed(!closed)
            }
          >
            <Menu />
          </button>
          <span>{t("Workspace")}</span>
          <span>/</span>
          <strong>{active && t(active[1])}</strong>
          <LanguagePicker />
          <button
            aria-label={t("Refresh data")}
            className="icon ml-auto"
            onClick={() => void queryClient.refetchQueries({ type: "active" })}
          >
            <RefreshCw className={busy ? "animate-spin" : ""} />
          </button>
        </div>
        <div className="content">
          <p className="preview-banner" role="note">
            {t("Local preview · staff access is not authenticated. Do not expose this interface publicly.")}
          </p>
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
createRoot(document.getElementById("root")!).render(
  <LanguageProvider><QueryClientProvider client={queryClient}>
    <HashRouter>
      <Workspace />
    </HashRouter>
  </QueryClientProvider></LanguageProvider>,
);
