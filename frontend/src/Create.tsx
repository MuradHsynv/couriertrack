import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useMutation } from "@tanstack/react-query";
import { api, refresh, type Order, type Courier } from "./api";
import { Dialog, Failure } from "./ui";
import { useTranslation } from "./Language";
import type { TranslationValues } from "./locale";

const orderSchema = z.object({
  recipient_name: z.string().trim().min(1).max(300),
  pickup_address: z.string().trim().min(1).max(300),
  dropoff_address: z.string().trim().min(1).max(300),
});
const courierSchema = z.object({
  name: z.string().trim().min(1).max(120),
  phone: z.string().trim().min(3).max(40),
});
type CreateProps = { close: () => void; done: (key: string, values: TranslationValues) => void };
export function NewOrder({ close, done }: CreateProps) {
  const { t } = useTranslation();
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm({ resolver: zodResolver(orderSchema) });
  const save = useMutation({
    mutationFn: (data: z.infer<typeof orderSchema>) =>
      api<Order>("/orders", "POST", data),
    onSuccess: (order) => {
      void refresh();
      done("Created {reference}", { reference: order.reference });
    },
  });
  return (
    <Dialog title={t("New order")} close={close}>
      <form onSubmit={handleSubmit((data) => save.mutate(data))}>
        {(["recipient_name", "pickup_address", "dropoff_address"] as const).map(
          (key, i) => (
            <label key={key}>
              {t(["Recipient name", "Pickup address", "Delivery address"][i])}
              <input {...register(key)} maxLength={300} required />
              {errors[key] && <small role="alert">{t("Enter a valid value.")}</small>}
            </label>
          ),
        )}
        <Failure error={save.error} />
        <button className="primary" disabled={save.isPending}>
          {t("Create order")}
        </button>
      </form>
    </Dialog>
  );
}
export function NewCourier({ close, done }: CreateProps) {
  const { t } = useTranslation();
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm({ resolver: zodResolver(courierSchema) });
  const save = useMutation({
    mutationFn: (data: z.infer<typeof courierSchema>) =>
      api<Courier>("/couriers", "POST", data),
    onSuccess: (c) => {
      void refresh();
      done("Added {name}", { name: c.name });
    },
  });
  return (
    <Dialog title={t("New courier")} close={close}>
      <form onSubmit={handleSubmit((data) => save.mutate(data))}>
        <label>
          {t("Full name")}
          <input {...register("name")} maxLength={120} required />
          {errors.name && <small role="alert">{t("A name is required.")}</small>}
        </label>
        <label>
          {t("Phone number")}
          <input type="tel" {...register("phone")} maxLength={40} required />
          {errors.phone && (
            <small role="alert">{t("Enter at least three characters.")}</small>
          )}
        </label>
        <Failure error={save.error} />
        <button className="primary" disabled={save.isPending}>
          {t("Add courier")}
        </button>
      </form>
    </Dialog>
  );
}
