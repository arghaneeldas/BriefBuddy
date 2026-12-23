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
    const checkWidth = async () => {
      if (
        await page.evaluate(
          () => document.documentElement.scrollWidth > innerWidth + 1,
        )
      )
        throw Error("Horizontal overflow at " + width);
    };
    await page.getByRole("heading", { name: "Projects" }).waitFor();
    await checkWidth();
    await click("Use dark mode");
    await page.locator(".darkDesk").waitFor();
    await click("Use light mode");
    await click("Pause motion");
    await click("Enable motion");
    await page.keyboard.press("Control+k");
    await page.getByRole("dialog").getByRole("textbox").fill("new project");
    await page.keyboard.press("Enter");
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
    await checkWidth();
    await page.getByLabel("Search requirements").fill("fast");
    if ((await page.locator(".requirement").count()) !== 1)
      throw Error("Evidence filter");
    await page.getByLabel("Search requirements").fill("");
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
    await page.locator(".trail button").click();
    await page.locator(".entry").first().waitFor();
    await click("Pin Test booking");
    await click("Unpin Test booking");
    await page.getByLabel("Search projects").fill("no such project");
    await click("Clear filters");
    await page.locator(".entry").first().waitFor();
    await checkWidth();
    await page.emulateMedia({ reducedMotion: "reduce" });
    if (
      (await page
        .locator(".sunrise")
        .first()
        .evaluate((el) => getComputedStyle(el).animationName)) !== "none"
    )
      throw Error("Reduced motion");
    await page.close();
  }
} finally {
  await browser.close();
}
