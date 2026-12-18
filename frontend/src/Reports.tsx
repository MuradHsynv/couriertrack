import { orderCount } from "./locale";
import { dateText } from "./locale";
import { useTranslation } from "./Language";
import { useQuery } from "@tanstack/react-query";
import { CircleCheck, Package, TriangleAlert, Ban } from "lucide-react";
import { api } from "./api";
import { Title, Failure, Empty } from "./ui";

type Summary = {
  day: string;
  observed: string;
  total: number;
  delivered: number;
  failed: number;
  cancelled: number;
};
export default function Reports() {
  const { t, language } = useTranslation();
  const report = useQuery({
    queryKey: ["reports"],
    staleTime: 0,
    queryFn: async () => {
      const latest = await api<Summary>("/reports/orders");
      const history = await api<Summary[]>("/reports/history");
      return { latest, history };
    },
  });
  const current = report.data?.latest;
  return (
    <>
      <Title
        name={t("Reports")}
        description={t(
          "Current order totals and the last 30 recorded snapshots.",
        )}
      />
      <Failure error={report.error} retry={() => void report.refetch()} />
      {report.isPending && <Empty>{t("Loading reports…")}</Empty>}
      {current && (
        <>
          <div className="grid grid-cols-2 gap-5 md:grid-cols-4 my-8">
            {(
              [
                [t("All orders"), current.total, Package, "var(--blue)"],
                [t("Delivered"), current.delivered, CircleCheck, "#139667"],
                [t("Failed"), current.failed, TriangleAlert, "#d97706"],
                [t("Cancelled"), current.cancelled, Ban, "var(--muted)"],
              ] as const
            ).map(([name, value, Icon, color]) => (
              <div className="flex items-center gap-3" key={name}>
                <Icon size={28} color={color} />
                <div>
                  <div className="muted text-sm">{name}</div>
                  <strong className="text-3xl">
                    {value.toLocaleString(language)}
                  </strong>
                </div>
              </div>
            ))}
          </div>
          <section className="panel">
            <div className="py-5">
              <h2>{t("Order snapshots")}</h2>
              <p className="muted mt-2 text-sm">
                {t(
                  "Each row shows all orders as of the last report viewed that day, in Baku time.",
                )}
              </p>
            </div>
            {report.data?.history.map((r) => (
              <article
                key={r.day}
                className="py-5 border-t border-[var(--border)]"
              >
                <div className="flex flex-wrap justify-between gap-2">
                  <strong>{dateText(r.observed, language)}</strong>
                  <span>{orderCount(r.total, language)}</span>
                </div>
                <div
                  className="flex h-3 overflow-hidden rounded-full my-4 bg-[var(--rail)]"
                  aria-hidden="true"
                >
                  {r.total > 0 &&
                    (
                      [
                        [r.delivered, "#139667"],
                        [r.failed, "#d97706"],
                        [r.cancelled, "#8792a6"],
                      ] as const
                    ).map(([n, color]) => (
                      <div
                        key={color}
                        style={{
                          width: (100 * n) / r.total + "%",
                          backgroundColor: color,
                        }}
                      />
                    ))}
                </div>
                <div className="flex flex-wrap gap-x-6 gap-y-2 text-sm muted">
                  <span>
                    {r.delivered} {t("delivered")}
                  </span>
                  <span>
                    {r.failed} {t("failed")}
                  </span>
                  <span>
                    {r.cancelled} {t("cancelled")}
                  </span>
                  <span>
                    {r.total - r.delivered - r.failed - r.cancelled}{" "}
                    {t("in progress")}
                  </span>
                </div>
              </article>
            ))}
          </section>
        </>
      )}
    </>
  );
}
