import { test, expect, type Page } from "@playwright/test";
async function say(page: Page, message: string) {
  await page.getByLabel("Message Genie").fill(message);
  await page.getByRole("button", { name: "Send", exact: true }).click();
  await expect(page.getByRole("button", { name: "New chat" })).toBeEnabled();
}
test("shop, preview, edit, approve and cancel", async ({ page }, info) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  const start = page.getByRole("button", { name: /Something spicy/ });
  await expect(start).toBeEnabled();
  await page.evaluate(() => document.fonts.ready);
  if (process.env.CAPTURE)
    await page.screenshot({
      timeout: 5000,
      path: "../local-data/home-" + info.project.name + ".png",
      fullPage: true,
    });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBeTruthy();
  await start.click();
  await expect(page.locator(".choice").first()).toBeVisible();
  await page.locator(".choice").first().click();
  await expect(
    page.getByRole("button", { name: /Place order/ }),
  ).toBeInViewport({ ratio: 0.98 });
  if (process.env.CAPTURE)
    await page.screenshot({
      timeout: 5000,
      path: "../local-data/preview-" + info.project.name + ".png",
      fullPage: true,
    });
  await page.getByText("Why this meal?").click();
  await expect(page.getByText(/min prep/)).toBeVisible();
  await page.getByRole("button", { name: /Place order/ }).click();
  await expect(page.getByText(/Order placed for/)).toBeVisible();
  await page.getByRole("button", { name: "Orders", exact: true }).click();
  await page.getByRole("dialog").getByText("Cancel order").click();
  await expect(
    page.getByRole("dialog").getByText("cancelled", { exact: false }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Close" }).click();
  await page.getByRole("button", { name: "Account and preferences" }).click();
  await page.getByLabel("Deliver in").selectOption("Pune");
  await page.getByRole("button", { name: "Save preferences" }).click();
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await say(page, "Dosa House 41 se do chole bhature, ₹500 ke andar");
  await expect(
    page.getByRole("button", { name: /Place order · ₹456/ }),
  ).toBeVisible();
  await say(page, "Make it nine. My new budget is ₹2100");
  await page.getByRole("button", { name: /Place order · ₹2,052/ }).click();
  await expect(
    page.getByRole("button", { name: /Confirm again/ }),
  ).toBeEnabled();
  await say(page, "Haan, par ek kam kar do");
  await expect(
    page.getByRole("button", { name: /Place order · ₹1,824/ }),
  ).toBeEnabled();
  expect(errors).toEqual([]);
});
test("identity and recovery", async ({ page }) => {
  await page.goto("/");
  const profile = page.getByRole("button", { name: "Account and preferences" });
  await profile.click();
  await page.getByRole("button", { name: "Create account" }).click();
  const uid = "ui-" + crypto.randomUUID();
  const password = crypto.randomUUID();
  const auth = async (button: string, pw: string) => {
    await page.getByLabel("Username").fill(uid);
    await page.getByLabel("Password").fill(pw);
    await page.getByRole("button", { name: button, exact: true }).click();
  };
  await auth("Create account", password);
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await profile.click();
  await page.getByText("Sign out").click();
  await page.waitForLoadState("domcontentloaded");
  await profile.click();
  await page.getByRole("button", { name: "Sign in" }).click();
  await auth("Sign in", "invalid-pass");
  await expect(page.getByRole("alert")).toBeVisible();
  await auth("Sign in", password);
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await say(page, "make it two");
  await expect(page.getByText(/Which dish/)).toBeVisible();
});

test("keyboard recovery and starting over with a pending preview", async ({
  page,
}) => {
  await page.goto("/");
  await expect(
    page.getByRole("button", { name: "Account and preferences" }),
  ).toBeEnabled();
  const box = page.getByLabel("Message Genie");
  await box.fill("Order from Spice House 7, whatever they recommend");
  await box.press("Enter");
  await expect(page.getByText(/couldn’t find that/)).toBeVisible();
  await say(page, "Order something spicy under 300 in 30 minutes, no peanuts");
  await expect(
    page.getByRole("button", { name: /Place order/ }),
  ).toBeInViewport({ ratio: 0.98 });
  await page.getByRole("button", { name: "New chat" }).click();
  await expect(page.getByText("Try asking")).toBeVisible();
  await say(page, "yes");
  await expect(page.getByText(/no current preview/)).toBeVisible();
  await page.getByRole("button", { name: "Orders", exact: true }).click();
  await expect(page.getByText("No orders yet")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toHaveCount(0);
});
