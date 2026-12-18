import { useMutation, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Search, UserPlus } from "lucide-react";
import { api, useCouriers, queryClient } from "./api";
import { Title, Dialog, Failure, Empty } from "./ui";
import type { Profile } from "./Session";
const roles = {
  admin: "Administrator",
  courier: "Courier",
  dispatcher: "Dispatcher",
};
export default function Users() {
  const me = queryClient.getQueryData<Profile>(["session"]);
  const staff = useQuery({
    queryKey: ["staff"],
    queryFn: () => api<Profile[]>("/auth/users"),
  });
  const couriers = useCouriers();
  const [search, setSearch] = useState("");
  const [role, setRole] = useState("dispatcher");
  const [create, setCreate] = useState(false);
  const [target, setTarget] = useState<Profile>();
  const [success, setSuccess] = useState("");
  const [pending, setPending] = useState(false);
  const [failure, setFailure] = useState<unknown>();
  const available = couriers.data?.filter(
    (c) => !staff.data?.some((u) => u.courier_id === c.id),
  );
  const rows = staff.data?.filter((u) =>
    u.login.includes(search.trim().toLowerCase()),
  );
  const toggle = useMutation({
    mutationFn: (account: Profile) =>
      api<Profile>("/auth/users/" + account.id, "PATCH", {
        active: !account.active,
      }),
    onSuccess: async (u) => {
      await staff.refetch();
      setTarget(undefined);
      setSuccess(u.login + (u.active ? " enabled." : " disabled."));
    },
  });
  return (
    <>
      <Title
        name="Staff accounts"
        description="Manage access to the dispatch and courier workspaces."
        action={
          <button
            className="primary"
            onClick={() => {
              setRole("dispatcher");
              setFailure(undefined);
              setCreate(true);
            }}
          >
            <UserPlus />
            Add user
          </button>
        }
      />
      {success && (
        <p className="success" role="status">
          {success}
        </p>
      )}
      <section className="panel">
        <div className="filters">
          <label className="search">
            <Search />
            <input
              type="search"
              aria-label="Search staff"
              placeholder="Search username"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </label>
        </div>
        <Failure error={staff.error} retry={() => void staff.refetch()} />
        <Failure error={couriers.error} retry={() => void couriers.refetch()} />
        {staff.isPending && <Empty>Loading accounts…</Empty>}
        {rows?.length === 0 && <Empty>No matching staff.</Empty>}
        {!!rows?.length && (
          <table className="couriers">
            <thead>
              <tr>
                <th>Username</th>
                <th>Role</th>
                <th>Access</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((u) => (
                <tr key={u.id}>
                  <td>{u.login}</td>
                  <td data-label="Role">
                    {roles[u.role]}
                    {u.courier_id && (
                      <div className="muted">
                        {
                          couriers.data?.find((c) => c.id === u.courier_id)
                            ?.name
                        }
                      </div>
                    )}
                  </td>
                  <td>
                    <span
                      className={
                        "badge " + (u.active ? "DELIVERED" : "CANCELLED")
                      }
                    >
                      <i />
                      {u.active ? "Enabled" : "Disabled"}
                    </span>
                  </td>
                  <td>
                    {me?.id === u.id ? (
                      "Your account"
                    ) : (
                      <button
                        onClick={() => {
                          toggle.reset();
                          setTarget(u);
                        }}
                      >
                        {u.active ? "Disable" : "Enable"}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
      {create && (
        <Dialog title="Add staff account" close={() => setCreate(false)}>
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              setFailure(undefined);
              setPending(true);
              const data = Object.fromEntries(new FormData(e.currentTarget));
              try {
                const added = await api<Profile>("/auth/users", "POST", data);
                setSearch("");
                setCreate(false);
                setSuccess("Created " + added.login + ".");
                await staff.refetch();
              } catch (err) {
                setFailure(err);
              } finally {
                setPending(false);
              }
            }}
          >
            <label>
              Username
              <input
                required
                minLength={3}
                maxLength={64}
                name="login"
                autoComplete="off"
                pattern="[a-zA-Z0-9_.\-]+"
              />
            </label>
            <label>
              New password
              <input
                type="password"
                required
                name="password"
                autoComplete="new-password"
                minLength={12}
                maxLength={256}
              />
            </label>
            <label>
              Role
              <select
                name="role"
                value={role}
                onChange={(e) => setRole(e.target.value)}
              >
                {Object.entries(roles).map(([value, label]) => (
                  <option key={value} value={value}>
                    {label}
                  </option>
                ))}
              </select>
            </label>
            {role === "courier" && (
              <label>
                Courier profile
                <select name="courier_id" defaultValue="" required>
                  <option value="">Choose an unlinked courier</option>
                  {available?.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name} · {c.phone}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <Failure error={failure} />
            <button className="primary" disabled={pending}>
              Create account
            </button>
          </form>
        </Dialog>
      )}
      {target && (
        <Dialog
          title={(target.active ? "Disable " : "Enable ") + target.login + "?"}
          close={() => setTarget(undefined)}
        >
          <div className="flow">
            <p>
              {target.active
                ? "Current sessions will be revoked. Courier availability is managed separately."
                : "This person will be able to sign in again."}
            </p>
            <Failure error={toggle.error} />
            <button
              className={target.active ? "danger" : "primary"}
              disabled={toggle.isPending}
              onClick={() => toggle.mutate(target)}
            >
              Confirm
            </button>
          </div>
        </Dialog>
      )}
    </>
  );
}
