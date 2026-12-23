import { chromium } from "playwright";
import { randomUUID } from "node:crypto";
import { mkdir } from "node:fs/promises";
const browser = await chromium.launch();
try {
  await mkdir("screenshots", { recursive: true });
  for (const width of [1280, 390]) {
    const page = await browser.newPage({ viewport: { width, height: 850 } });
    page.setDefaultTimeout(10000);
    await page.goto("http://localhost:8000");
    await page.getByRole("button", { name: /Create an account/ }).click();
    await page.getByLabel("Email").fill(randomUUID() + "@example.test");
    await page.getByLabel("Password", { exact: true }).fill(randomUUID());
    const click = async (name) =>
      page.getByRole("button", { name, exact: true }).click();
    await click("Create account");
    await click("New project");
    await page.getByLabel("Project name").fill("Test booking");
    await page.getByLabel("Domain").selectOption("Booking");
    await click("Create project");
    await click("Add sample");
    await click("Extract requirements");
    await page.getByText("R3 · Unclear", { exact: false }).waitFor();
    await page.screenshot({
      path: "screenshots/requirements-" + width + ".png",
      fullPage: true,
    });
    await click("Continue to discovery");
    await page
      .getByLabel("Your answer")
      .fill("Booking pages must load in under 2 seconds.");
    await click("Save answer");
    await page
      .getByText("Who will use the product and what can each person do?", {
        exact: true,
      })
      .waitFor();
    await page
      .getByLabel("Your answer")
      .fill("Staff manage bookings and customers reserve slots.");
    await click("Save answer");
    await page
      .getByText("What happens when two people request the same slot?", {
        exact: true,
      })
      .waitFor();
    if (
      await page.evaluate(
        () => document.documentElement.scrollWidth > innerWidth,
      )
    )
      throw Error("Horizontal overflow");
    await page.close();
  }
} finally {
  await browser.close();
}
