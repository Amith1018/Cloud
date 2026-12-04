import "@testing-library/jest-dom";
import { render, screen } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import StatusBadge from "./components/common/StatusBadge";
import SlotGridMap from "./components/parking/SlotGridMap";

describe("SmartPark UI Components", () => {
  it("renders slot status badges accurately", () => {
    render(<StatusBadge status="available" />);
    expect(screen.getByText("available")).toBeInTheDocument();
  });

  it("renders visual parking slot map and allows clicking available slots only", () => {
    const onSelect = vi.fn();
    const slots = [
      { id: 1, slot_code: "SLOT_A01", floor_level: "Level 1", slot_type: "standard", status: "available" },
      { id: 2, slot_code: "SLOT_A02", floor_level: "Level 1", slot_type: "ev", status: "occupied" },
      { id: 3, slot_code: "SLOT_A03", floor_level: "Level 1", slot_type: "standard", status: "maintenance" },
    ];
    render(<SlotGridMap slots={slots} onSelectSlot={onSelect} />);

    const availableBtn = screen.getByText("SLOT_A01").closest("button");
    const occupiedBtn = screen.getByText("SLOT_A02").closest("button");
    const maintBtn = screen.getByText("SLOT_A03").closest("button");

    expect(availableBtn).not.toBeDisabled();
    expect(occupiedBtn).toBeDisabled();
    expect(maintBtn).toBeDisabled();

    availableBtn.click();
    expect(onSelect).toHaveBeenCalledTimes(1);
    expect(onSelect).toHaveBeenCalledWith(slots[0]);
  });
});
