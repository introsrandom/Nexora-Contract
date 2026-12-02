import { Route, Routes } from "react-router-dom";

import { AppShell } from "./AppShell";
import { HomePage } from "../pages/HomePage";
import { SystemPage } from "../pages/SystemPage";

export function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route index element={<HomePage />} />
        <Route path="sistema" element={<SystemPage />} />
      </Route>
    </Routes>
  );
}
