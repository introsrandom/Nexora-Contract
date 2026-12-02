import { es } from "../../i18n/es";
import { useReady } from "../../features/system/queries";
import { StatusPill, type StatusTone } from "../ui/StatusPill";

export function SystemStatus() {
  const { data, isPending, isError } = useReady();

  if (isPending) {
    return <StatusPill tone="muted" label={es.status.checking} pulse />;
  }

  if (isError || !data) {
    return <StatusPill tone="error" label={es.status.offline} />;
  }

  const tone: StatusTone = data.status === "ok" ? "ok" : "warn";
  return (
    <StatusPill
      tone={tone}
      label={data.status === "ok" ? es.status.ok : es.status.degraded}
    />
  );
}
