import "@testing-library/jest-dom";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import StatusBadge from "./components/common/StatusBadge";
import SlotGridMap from "./components/parking/SlotGridMap";
import BookingModal from "./components/parking/BookingModal";
import { ToastProvider } from "./context/ToastContext";
import { reservationService } from "./services/reservationService";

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

  it("validates 12-digit Aadhaar Number in BookingModal before submitting", async () => {
    const createSpy = vi
      .spyOn(reservationService, "createReservation")
      .mockResolvedValue({ data: { reservation: { id: 1 }, email_delivery: { delivered: true } } });

    render(
      <ToastProvider>
        <BookingModal
          isOpen
          onClose={vi.fn()}
          area={{ id: 1, name: "City Hub", hourly_rate: 3, currency: "SGD" }}
          slot={{ id: 10, slot_code: "SLOT_01", floor_level: "Level 1", zone: "A", slot_type: "standard" }}
          defaultVehicle="KA01AB1234"
        />
      </ToastProvider>
    );

    const aadhaarInput = screen.getByLabelText(/Aadhaar Number/i);
    // Rejects non-digits and enforces 12-digit validation
    fireEvent.change(aadhaarInput, { target: { value: "1234abc56" } });
    expect(aadhaarInput.value).toBe("123456");

    fireEvent.click(screen.getByRole("button", { name: /Confirm Reservation/i }));
    expect(screen.getByText(/Aadhaar Number must be exactly 12 digits/i)).toBeInTheDocument();
    expect(createSpy).not.toHaveBeenCalled();

    fireEvent.change(aadhaarInput, { target: { value: "123456789012" } });
    fireEvent.click(screen.getByRole("button", { name: /Confirm Reservation/i }));
    expect(createSpy).toHaveBeenCalledWith(
      expect.objectContaining({
        slot_id: 10,
        vehicle_number: "KA01AB1234",
        aadhaar_number: "123456789012",
      })
    );
    createSpy.mockRestore();
  });
});
