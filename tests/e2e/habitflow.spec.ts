import { expect, test } from "@playwright/test";

test.describe("HabitFlow Core E2E Journeys", () => {
  test("register, create daily target, complete target, run focus timer, create goal, and write journal", async ({
    page,
  }) => {
    const email = `e2e_${Date.now()}@example.com`;
    await page.goto("/register");
    await page.getByLabel("First name").fill("E2E");
    await page.getByLabel("Email").fill(email);
    await page.getByLabel("Password").fill("StrongPass123!");
    await page.getByRole("button", { name: /Create Account/i }).click();

    await expect(page).toHaveURL(/\/dashboard/);

    // Create and complete a daily target
    await page.goto("/habits");
    await page.getByRole("button", { name: /New Daily Target/i }).click();
    await page.getByPlaceholder("e.g., Study Physics, Drink Water, Read").fill("Read 15 pages");
    await page.getByRole("button", { name: /Create Daily Target/i }).click();
    await expect(page.getByText("Read 15 pages")).toBeVisible();
    await page.getByRole("button", { name: /Mark Done/i }).first().click();

    // Start and complete focus timer
    await page.goto("/focus");
    await page.getByRole("button", { name: /Start pomodoro/i }).click();
    await page.getByRole("button", { name: /Complete/i }).click();

    // Create a streak-connected goal
    await page.goto("/goals");
    await page.getByPlaceholder(/Goal or Exam name/i).fill("Complete Security Course");
    await page.getByRole("button", { name: /Add Goal/i }).click();
    await expect(page.getByText("Complete Security Course")).toBeVisible();

    // Write a journal reflection
    await page.goto("/journal");
    await page.getByPlaceholder(/Write today's reflection/i).fill("Productive study session today.");
    await page.getByRole("button", { name: /Save Reflection/i }).click();
    await expect(page.getByText("Productive study session today.")).toBeVisible();
  });
});
