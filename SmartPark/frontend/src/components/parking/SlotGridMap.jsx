import { Zap, Accessibility, Car } from "lucide-react";

const SLOT_STYLE = {
  available:
    "border-emerald-400 bg-emerald-50 text-emerald-900 hover:bg-emerald-100 dark:border-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-200",
  occupied:
    "border-red-300 bg-red-50 text-red-900 dark:border-red-800 dark:bg-red-950/60 dark:text-red-200 cursor-not-allowed",
  reserved:
    "border-amber-300 bg-amber-50 text-amber-900 dark:border-amber-800 dark:bg-amber-950/60 dark:text-amber-200 cursor-not-allowed",
  maintenance:
    "border-slate-300 bg-slate-200 text-slate-600 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-400 cursor-not-allowed",
};

const DOT_STYLE = {
  available: "bg-emerald-500",
  occupied: "bg-red-500",
  reserved: "bg-amber-500",
  maintenance: "bg-slate-500",
};

export default function SlotGridMap({
  slots = [],
  selectedSlotId = null,
  onSelectSlot = null,
  allowSelectAny = false,
}) {
  return (
    <div>
      {/* Legend */}
      <div className="mb-4 flex flex-wrap items-center gap-4 text-xs font-medium text-slate-600 dark:text-slate-300">
        <span className="inline-flex items-center gap-1.5">
          <span className="h-3 w-3 rounded-full bg-emerald-500" /> Available
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-3 w-3 rounded-full bg-red-500" /> Occupied
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-3 w-3 rounded-full bg-amber-500" /> Reserved
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-3 w-3 rounded-full bg-slate-500" /> Out of Service
        </span>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6">
        {slots.map((slot) => {
          const isAvailable = slot.status === "available";
          const clickable = Boolean(onSelectSlot) && (isAvailable || allowSelectAny);
          const isSelected = selectedSlotId === slot.id;

          return (
            <button
              key={slot.id}
              type="button"
              disabled={!clickable}
              onClick={() => clickable && onSelectSlot(slot)}
              className={`relative flex flex-col items-start justify-between rounded-xl border-2 p-3 text-left transition-all ${
                SLOT_STYLE[slot.status] || SLOT_STYLE.maintenance
              } ${isSelected ? "ring-2 ring-blue-600 ring-offset-2 dark:ring-offset-slate-900" : ""}`}
            >
              <div className="flex w-full items-center justify-between">
                <span className="text-xs font-bold">{slot.slot_code}</span>
                <span className={`h-2.5 w-2.5 rounded-full ${DOT_STYLE[slot.status] || DOT_STYLE.maintenance}`} />
              </div>

              <div className="mt-3 flex w-full items-center justify-between text-[11px] opacity-85">
                <span>{slot.floor_level}</span>
                {slot.slot_type === "ev" ? (
                  <Zap className="h-3.5 w-3.5" />
                ) : slot.slot_type === "disabled" ? (
                  <Accessibility className="h-3.5 w-3.5" />
                ) : (
                  <Car className="h-3.5 w-3.5" />
                )}
              </div>

              <span className="mt-1 text-[10px] font-semibold uppercase tracking-wider">
                {slot.status === "maintenance" ? "Out of service" : slot.status}
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
