import { render, screen } from "@testing-library/react";
import { BrowserRouter } from "react-router-dom";

import { HomePage } from "./HomePage";

describe("HomePage", () => {
  it("presenta el principio de original inmutable", () => {
    render(
      <BrowserRouter>
        <HomePage />
      </BrowserRouter>
    );

    expect(
      screen.getByRole("heading", { level: 1, name: "El documento original no se toca." })
    ).toBeInTheDocument();
    expect(screen.getByText("Original inmutable")).toBeInTheDocument();
  });

  it("enlaza al estado del sistema y a la documentación de la API", () => {
    render(
      <BrowserRouter>
        <HomePage />
      </BrowserRouter>
    );

    expect(screen.getByRole("link", { name: /Ver estado del sistema/i })).toHaveAttribute(
      "href",
      "/sistema"
    );
    expect(screen.getByRole("link", { name: /Documentación de la API/i })).toHaveAttribute(
      "href",
      "/api/docs"
    );
  });
});
