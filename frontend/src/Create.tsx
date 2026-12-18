import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { useMutation } from "@tanstack/react-query";
import { api, refresh, type Order, type Courier } from "./api";
import { Dialog, Failure } from "./ui";

const orderSchema = z.object({
  recipient_name: z.string().trim().min(1).max(300),
  pickup_address: z.string().trim().min(1).max(300),
  dropoff_address: z.string().trim().min(1).max(300),
});
const courierSchema = z.object({
  name: z.string().trim().min(1).max(120),
  phone: z.string().trim().min(3).max(40),
});
type CreateProps = { close: () => void; done: (message: string) => void };
export function NewOrder({ close, done }: CreateProps) {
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
      done("Created " + order.reference);
    },
  });
  return (
    <Dialog title="New order" close={close}>
      <form onSubmit={handleSubmit((data) => save.mutate(data))}>
        {(["recipient_name", "pickup_address", "dropoff_address"] as const).map(
          (key, i) => (
            <label key={key}>
              {["Recipient name", "Pickup address", "Delivery address"][i]}
              <input {...register(key)} maxLength={300} required />
              {errors[key] && <small role="alert">Enter a valid value.</small>}
            </label>
          ),
        )}
        <Failure error={save.error} />
        <button className="primary" disabled={save.isPending}>
          Create order
        </button>
      </form>
    </Dialog>
  );
}
export function NewCourier({ close, done }: CreateProps) {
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
      done("Added " + c.name);
    },
  });
  return (
    <Dialog title="New courier" close={close}>
      <form onSubmit={handleSubmit((data) => save.mutate(data))}>
        <label>
          Full name
          <input {...register("name")} maxLength={120} required />
          {errors.name && <small role="alert">A name is required.</small>}
        </label>
        <label>
          Phone number
          <input type="tel" {...register("phone")} maxLength={40} required />
          {errors.phone && (
            <small role="alert">Enter at least three characters.</small>
          )}
        </label>
        <Failure error={save.error} />
        <button className="primary" disabled={save.isPending}>
          Add courier
        </button>
      </form>
    </Dialog>
  );
}
