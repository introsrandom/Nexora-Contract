import { render, screen } from "@testing-library/react";

import { StatusPill } from "./StatusPill";

describe("StatusPill", () => {
  it("expone el estado como role=status para tecnologías de asistencia", () => {
    render(<StatusPill tone="ok" label="Sistema operativo" />);

    expect(screen.getByRole("status")).toHaveTextContent("Sistema operativo");
  });

  it("marca el estado de error con el tono correspondiente", () => {
    render(<StatusPill tone="error" label="API sin conexión" />);

    expect(screen.getByRole("status").className).toContain("text-clay");
  });
});
