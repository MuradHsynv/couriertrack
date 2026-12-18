import { useTranslation, LanguagePicker } from "./Language";
import { useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery } from "@tanstack/react-query";
import { ChevronsRight, LogOut, Eye, EyeOff } from "lucide-react";
import { api, ApiError, queryClient } from "./api";
import { Failure } from "./ui";
import "./session.css";
export type Profile = {
  id: string;
  role: "admin" | "dispatcher" | "courier";
  login: string;
  active: boolean;
  courier_id: string | null;
};
const sessionKey = ["session"];

function Login() {
  const { t } = useTranslation();
  const [show, setShow] = useState(false);
  const [error, setError] = useState<unknown>();
  const [pending, setPending] = useState(false);
  return (
    <div className="app signIn">
      <section className="panel">
        <div className="brand">
          <ChevronsRight />
          CourierTrack
          <LanguagePicker />
        </div>
        <h1>{t("Staff sign in")}</h1>
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            const form = e.currentTarget;
            const fields = new FormData(form);
            setPending(true);
            setError(undefined);
            try {
              await api<Profile>("/auth/login", "POST", {
                login: fields.get("login"),
                password: fields.get("password"),
              });
              form.reset();
              queryClient.clear();
              window.location.reload();
            } catch (err) {
              setError(err);
              setPending(false);
            }
          }}
        >
          <label>
            {t("Username")}
            <input
              required
              maxLength={64}
              minLength={3}
              name="login"
              autoComplete="username"
              autoCapitalize="none"
            />
          </label>
          <div className="secretField">
            <label htmlFor="staffPassword">{t("Password")}</label>
            <input
              id="staffPassword"
              required
              maxLength={256}
              type={show ? "text" : "password"}
              name="password"
              autoComplete="current-password"
            />
            <button
              type="button"
              aria-label={show ? t("Hide password") : t("Show password")}
              onClick={() => setShow(!show)}
            >
              {show ? <EyeOff /> : <Eye />}
            </button>
          </div>
          <Failure error={error} />
          <button className="primary" disabled={pending}>
            {pending ? t("Signing in…") : t("Sign in")}
          </button>
        </form>
        <p className="muted">
          {t("For a password reset, contact your administrator.")}
        </p>
        <Link to="/track">{t("Track a parcel without signing in")}</Link>
      </section>
    </div>
  );
}
export function SessionGate({
  children,
}: {
  children: (user: Profile | null) => ReactNode;
}) {
  const { t } = useTranslation();
  const me = useQuery({
    queryKey: sessionKey,
    queryFn: () => api<Profile | null>("/auth/me"),
    staleTime: 0,
    refetchInterval: 60000,
    refetchOnWindowFocus: "always",
    gcTime: 0,
  });
  if (me.isPending)
    return (
      <p className="empty" role="status">
        {t("Checking session…")}
      </p>
    );
  if (me.error) {
    if (me.error instanceof ApiError && me.error.status === 401)
      return <Login />;
    return <Failure error={me.error} retry={() => void me.refetch()} />;
  }
  return children(me.data);
}
export function Logout({ user }: { user: Profile }) {
  const { t } = useTranslation();
  const logout = useMutation({
    mutationFn: () => api("/auth/logout", "POST"),
    onSuccess: () => {
      queryClient.clear();
      window.location.replace("/#/orders");
      window.location.reload();
    },
  });
  return (
    <>
      <button
        className="icon"
        aria-label={t("Sign out")}
        title={t("Sign out ·") + " " + user.login}
        disabled={logout.isPending}
        onClick={() => logout.mutate()}
      >
        <LogOut />
      </button>
      {logout.error && (
        <p className="signoutError" role="alert">
          {t("Sign out failed. Please retry.")}
        </p>
      )}
    </>
  );
}
