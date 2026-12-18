import { useTranslation } from "./Language";
import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Plus, Search } from "lucide-react";
import { api, refresh, useCouriers, type Courier } from "./api";
import { Dialog, Empty, Failure, Title } from "./ui";
import { NewCourier } from "./Create";

export default function Couriers() {
  const { t } = useTranslation();
  const query = useCouriers();
  const [adding, setAdding] = useState(false);
  const [target, setTarget] = useState<Courier>();
  const [search, setSearch] = useState("");
  const [notice, setNotice] = useState("");
  const rows = query.data?.filter((c) =>
    (c.name + " " + c.phone)
      .toLowerCase()
      .includes(search.trim().toLowerCase()),
  );
  const update = useMutation({
    mutationFn: (c: Courier) =>
      api<Courier>("/couriers/" + c.id, "PATCH", { is_active: !c.is_active }),
    onSuccess: async (c) => {
      await refresh();
      setTarget(undefined);
      setNotice(
        c.name + (c.is_active ? " " + t("activated") : " " + t("deactivated")),
      );
    },
  });
  return (
    <>
      <Title
        name={t("Couriers")}
        description={t("Manage your team and assignment availability.")}
        action={
          <button className="primary" onClick={() => setAdding(true)}>
            <Plus />
            {t("New courier")}
          </button>
        }
      />
      {notice && (
        <p className="success" role="status">
          {notice}
        </p>
      )}
      <section className="panel">
        <div className="filters">
          <label className="search">
            <Search />
            <input
              aria-label={t("Find a courier")}
              type="search"
              placeholder={t("Find by name or phone")}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </label>
        </div>
        <Failure error={query.error} retry={() => void query.refetch()} />
        {query.isPending && <Empty>{t("Loading couriers…")}</Empty>}
        {rows?.length === 0 && <Empty>{t("No couriers found.")}</Empty>}
        {!!rows?.length && (
          <table className="couriers">
            <thead>
              <tr>
                <th>{t("Name")}</th>
                <th>{t("Phone")}</th>
                <th>{t("Availability")}</th>
                <th>{t("Action")}</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((c) => (
                <tr key={c.id}>
                  <td>{c.name}</td>
                  <td data-label={t("Phone")}>{c.phone}</td>
                  <td>
                    <span
                      className={
                        "badge " + (c.is_active ? "DELIVERED" : "CANCELLED")
                      }
                    >
                      <i />
                      {c.is_active ? t("Active") : t("Inactive")}
                    </span>
                  </td>
                  <td>
                    <button
                      onClick={() => {
                        update.reset();
                        setTarget(c);
                      }}
                    >
                      {c.is_active ? t("Deactivate") : t("Activate")}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
      {adding && (
        <NewCourier
          close={() => setAdding(false)}
          done={(text) => {
            setAdding(false);
            setSearch("");
            setNotice(text);
          }}
        />
      )}
      {target && (
        <Dialog
          title={
            (target.is_active ? t("Deactivate") + " " : t("Activate") + " ") +
            target.name +
            "?"
          }
          close={() => setTarget(undefined)}
        >
          <div className="flow">
            <p>
              {target.is_active
                ? t("Only couriers without active orders can be deactivated.")
                : t("This courier will be eligible for assignments.")}
            </p>
            <Failure error={update.error} />
            <button
              className="primary"
              disabled={update.isPending}
              onClick={() => update.mutate(target)}
            >
              {t("Confirm")}
            </button>
          </div>
        </Dialog>
      )}
    </>
  );
}
