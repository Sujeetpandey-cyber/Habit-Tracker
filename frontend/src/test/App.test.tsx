import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import App from "../App";

describe("HabitFlow App", () => {
  it("renders landing page headline", () => {
    render(<App />);
    expect(
      screen.getByText(/Turn daily actions into consistent habits/i),
    ).toBeInTheDocument();
  });
});
