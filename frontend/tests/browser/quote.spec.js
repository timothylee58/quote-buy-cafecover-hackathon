import { test, expect } from "@playwright/test";

const button = (page, name) => page.getByRole("button", { name, exact: true });
const myQuotes = (page) => page.getByRole("banner").getByRole("link", { name: "My quotes" });

test.beforeEach(async ({ page }) => {
  // All artwork and both fonts used by the landing and quote views are local.
  await page.route("https://fonts.googleapis.com/**", (route) =>
    route.fulfill({ contentType: "text/css", body: "" }));
});

test.afterEach(async ({ page }) => {
  expect((await page.pageErrors()).map((error) => error.message)).toEqual([]);
});

async function fits(page, width) {
  await page.setViewportSize({ width, height: 844 });
  await page.evaluate(() => document.fonts.ready);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
}

async function price(page) {
  await button(page, "Get my price").click();
  await expect(page).toHaveURL(/\?id=\d+$/);
  return new URL(page.url()).searchParams.get("id");
}

async function example(page, id) {
  await page.goto("/#formCard");
  await page.getByLabel("Demo cases").selectOption(id);
  return price(page);
}

async function lookup(page, id) {
  await myQuotes(page).click();
  await page.getByLabel("Application number").fill(id);
  await button(page, "Open").click();
  await expect(page).toHaveURL("/?id=" + id);
}

test("storefront artwork, phone navigation and keyboard quote lookup", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Café insurance");
  await expect(page.locator(".scene")).toHaveJSProperty("naturalWidth", 1881);
  for (const width of [1440, 1280, 768, 390, 320]) await fits(page, width);
  const menu = button(page, "Menu");
  await menu.click();
  await expect(page.getByRole("link", { name: "How it works" })).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(menu).toBeFocused();
  await myQuotes(page).focus();
  await page.keyboard.press("Enter");
  await expect(page.getByLabel("Application number")).toBeFocused();
  await page.getByLabel("Application number").fill("99999999");
  await button(page, "Open").click();
  await expect(page.getByRole("alert")).toContainText("no quote numbered");
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toBeHidden();
  await expect(myQuotes(page)).toBeFocused();
});

test("all ten questions, explicit safety answers, instant price and saved details", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("main").getByRole("link", { name: "Get your quote" }).click();
  await expect(page.getByText("0 of 10 questions answered")).toBeVisible();
  for (const width of [320, 390, 768, 960, 1024, 1280, 1440]) await fits(page, width);
  await button(page, "Get my price").click();
  await expect(page.getByLabel("Business type")).toBeFocused();
  await page.getByLabel("Business type").selectOption("cafe");
  await page.getByLabel("Where is your business located?").selectOption("shop_lot");
  await page.getByLabel("Brick or concrete").check();
  await page.getByLabel("Building age").fill("5");
  await page.getByLabel("What cooking happens on your premises?").selectOption("no_fryer");
  await page.getByLabel("None", { exact: true }).check();
  await page.getByLabel("Fire extinguisher").check();
  await expect(page.getByLabel("None", { exact: true })).not.toBeChecked();
  await page.getByLabel("Fire alarm").check();
  await page.getByLabel("Number of staff").fill("4");
  await page.getByLabel("Yearly revenue").fill("250000");
  await page.getByLabel("Value of equipment and stock").fill("80000");
  await page.getByLabel("Claims in the last 3 years").fill("0");
  await expect(page.getByText("10 of 10 questions answered")).toBeVisible();
  const id = await price(page);
  await expect(button(page, "Buy for RM134.29")).toBeEnabled();
  await page.reload();
  await expect(page.getByLabel("Business type")).toHaveValue("cafe");
  await expect(page.getByLabel("Fire alarm")).toBeChecked();
  await expect(page.getByText("RM9.21")).toBeVisible();
  await button(page, "Café Cover home").click();
  await lookup(page, id);
  await fits(page, 320);
  await button(page, "Buy for RM134.29").click();
  await button(page, "Confirm purchase").click();
  await expect(page.getByText("Covered", { exact: true })).toBeVisible();
  await button(page, "Start again").click();
  await expect(page.getByText("0 of 10 questions answered")).toBeVisible();
});

test("a failed submission preserves answers and a retry uses the same rules", async ({ page }) => {
  await page.goto("/#formCard");
  await page.getByLabel("Describe your café").fill("My bakery has eight staff.");
  await button(page, "Fill the form for me").click();
  await expect(page.getByRole("status")).toContainText("Local match");
  await page.getByLabel("Demo cases").selectOption("bakery");
  await page.route("**/api/quotes", (route) => route.abort(), { times: 1 });
  await button(page, "Get my price").click();
  await expect(page.getByRole("alert")).toContainText("Could not reach");
  await expect(page.getByLabel("Number of staff")).toHaveValue("8");
  await price(page);
  await expect(button(page, "Buy for RM693.32")).toBeEnabled();
  await page.getByLabel("Number of staff").fill("30");
  await expect(page.getByText("RM693.32")).toHaveCount(0);
  await price(page);
  await expect(page.getByText("Review required")).toBeVisible();
});

test("the original RM720 example, recent list and quick demo validation still work", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("link", { name: "Try this example" }).click();
  await expect(page.getByLabel("Concrete", { exact: true })).toBeChecked();
  await expect(page.getByLabel("Yes", { exact: true })).toBeChecked();
  const id = await price(page);
  await expect(button(page, "Buy for RM720.00")).toBeEnabled();
  await button(page, "Café Cover home").click();
  await myQuotes(page).click();
  await button(page, "#" + id).click();
  await expect(button(page, "Buy for RM720.00")).toBeVisible();
  await page.getByLabel("Demo cases").selectOption("fryer-omitted");
  await button(page, "Get my price").click();
  await expect(page.getByRole("alert")).toContainText("deep fryer");
  await page.getByLabel("Demo cases").selectOption("revenue-above-1m");
  await price(page);
  await expect(page.getByText("Review required")).toBeVisible();
});

test("all seven triggers and a manual rate at RM10 million", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 800 });
  const id = await example(page, "manual");
  await expect(page.getByRole("complementary").getByRole("listitem")).toHaveCount(7);
  await fits(page, 320);
  await page.goto("/underwriter?application=" + id);
  const drawer = page.getByRole("dialog");
  await expect(drawer.getByText("Individual rate required")).toBeVisible();
  await expect(drawer.getByText("Suggested premium")).toHaveCount(0);
  await expect(drawer.locator(".case-answers dt")).toHaveCount(10);
  await expect(drawer.locator(".case-reasons p")).toHaveCount(7);
  expect(await drawer.evaluate((el) => el.scrollWidth <= el.clientWidth)).toBeTruthy();
  await drawer.getByLabel("Individual rate (%)").fill("0.184");
  await drawer.getByLabel(/Note to customer/).fill("Individually rated.");
  await button(drawer, "Preview offer").click();
  await expect(drawer.getByText("RM19,882.00", { exact: true })).toBeVisible();
  await button(drawer, "Send offer").click();
  await expect(drawer.getByText("Decision saved.")).toBeVisible();
  await page.goto("/?id=" + id);
  await button(page, "Reject offer").click();
  await expect(page.getByText("Offer rejected")).toBeVisible();
  await expect(page.getByRole("button", { name: /Buy for/ })).toHaveCount(0);
});

test("Restaurant C receives a conditional offer that requires explicit consent", async ({ page }) => {
  const id = await example(page, "restaurant");
  await expect(page.getByRole("complementary").getByRole("listitem")).toHaveCount(2);
  await expect(page.getByText(/2,111|2,290/)).toHaveCount(0);
  await button(page, "Back to quote").click();
  await button(page, "Underwriter").click();
  await expect(page).toHaveURL("/underwriter");
  await page.getByRole("searchbox").fill(id);
  await button(page, "Review application #" + id).click();
  const drawer = page.getByRole("dialog");
  await expect(drawer.getByText("RM2,111.50")).toBeVisible();
  await expect(drawer.getByText(/RM1,478.05.*RM4,223.00/)).toBeVisible();
  await drawer.getByText("With conditions", { exact: true }).click();
  await drawer.getByLabel("Adjustment (%)").fill("20");
  await drawer.getByRole("combobox", { name: "Reason" }).selectOption("UNUSUAL_COOKING");
  await drawer.getByLabel(/Install a kitchen hood/).check();
  await drawer.getByLabel(/Note to customer/).fill("Install within 60 days.");
  await button(drawer, "Preview offer").click();
  await expect(drawer.getByText("RM2,746.50", { exact: true })).toBeVisible();
  await drawer.getByLabel(/Note to customer/).fill("Install the hood within 60 days.");
  await expect(button(drawer, "Send offer")).toHaveCount(0);
  await button(drawer, "Preview offer").click();
  await button(drawer, "Send offer").click();
  await expect(drawer.getByText("Decision saved.")).toBeVisible();
  await button(drawer, "Close application").click();
  await page.getByRole("link", { name: "Decisions" }).click();
  await page.getByRole("searchbox").fill(id);
  const history = page.getByRole("table", { name: "Decision history" });
  await expect(history.getByText("Install the hood within 60 days.")).toBeVisible();
  await page.getByRole("link", { name: "Customer view" }).click();
  await lookup(page, id);
  await expect(page.getByText(/MS 1497/)).toBeVisible();
  const buy = button(page, "Buy for RM2,746.50");
  await expect(buy).toBeDisabled();
  await page.getByRole("checkbox", { name: /I accept/ }).check();
  await buy.click();
  await button(page, "Confirm purchase").click();
  await expect(page.getByText(/simulated premium is due/)).toBeVisible();
  await fits(page, 320);
});

test("the quick demo dashboard can still counteroffer and reopen the application", async ({ page }) => {
  const id = await example(page, "wood-fryer-3-staff");
  await page.goto("/underwriter?application=" + id);
  const drawer = page.getByRole("dialog");
  await drawer.getByText("Counter", { exact: true }).click();
  await drawer.getByLabel("Annual premium (RM)").fill("800");
  await drawer.getByLabel(/Note to customer/).fill("Reviewed cooking.");
  await button(drawer, "Send counteroffer").click();
  await expect(drawer.getByText("Decision saved.")).toBeVisible();
  await page.goto("/?id=" + id);
  await expect(button(page, "Buy for RM800.00")).toBeDisabled();
  await page.getByRole("checkbox", { name: /I accept/ }).check();
  await button(page, "Buy for RM800.00").click();
  await button(page, "Confirm purchase").click();
  await expect(page.getByText("Covered", { exact: true })).toBeVisible();
});

test("the rate guide shows all triggers and the fixed decisions at phone width", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 844 });
  await page.goto("/underwriter");
  const guide = page.getByRole("dialog", { name: "Rate guide" });
  await button(page, "Rate guide").click();
  await expect(guide.getByRole("listitem")).toHaveCount(7);
  await guide.getByText("Base rates and adjustments").click();
  await expect(guide.getByText("0.137%", { exact: true })).toBeVisible();
  await guide.getByText("Decisions, reasons and conditions").click();
  await expect(guide.getByRole("listitem")).toHaveCount(17);
  expect(await guide.evaluate((el) => el.scrollWidth <= el.clientWidth)).toBeTruthy();
  await page.keyboard.press("Escape");
  await expect(guide).toBeHidden();
});

test("a reviewer can decline with a reason and note but cannot reverse a saved decision", async ({ page }) => {
  const id = await example(page, "restaurant");
  await page.goto("/underwriter?application=" + id);
  const dialog = page.getByRole("dialog");
  await dialog.getByText("Decline", { exact: true }).click();
  await dialog.getByRole("combobox", { name: "Reason" }).selectOption("OLD_WIRING");
  const decline = button(dialog, "Decline application");
  await decline.click();
  await expect(dialog.getByLabel(/Note to customer/)).toBeFocused();
  await dialog.getByLabel(/Note to customer/).fill("Please arrange a wiring inspection.");
  await decline.click();
  await expect(dialog.getByText("Decision saved.")).toBeVisible();
  await expect(decline).toHaveCount(0);
  await page.goto("/?id=" + id);
  await expect(page.getByText("Declined", { exact: true })).toBeVisible();
  await expect(page.getByText(/Please arrange a wiring inspection/)).toBeVisible();
  await expect(page.getByRole("button", { name: /Buy for/ })).toHaveCount(0);
});

test("adjustment limits, reasons and consent are enforced on a discounted offer", async ({ page }) => {
  const id = await example(page, "restaurant");
  await page.goto("/underwriter?application=" + id);
  const dialog = page.getByRole("dialog");
  await dialog.getByText("Adjust price", { exact: true }).click();
  const adjustment = dialog.getByLabel("Adjustment (%)");
  for (const invalid of ["-30.01", "100.01"]) {
    await adjustment.fill(invalid);
    expect(await adjustment.evaluate((field) => field.validity.valid)).toBe(false);
  }
  await adjustment.fill("-30");
  await dialog.getByRole("combobox", { name: "Reason" }).selectOption("GOOD_RISK_MANAGEMENT");
  await dialog.getByLabel(/Note to customer/).fill("Safety practices reviewed.");
  await button(dialog, "Preview offer").click();
  await expect(dialog.getByText("RM1,478.05", { exact: true })).toBeVisible();
  await button(dialog, "Send offer").click();
  await expect(dialog.getByText("Decision saved.")).toBeVisible();
  await page.goto("/?id=" + id);
  await expect(button(page, "Buy for RM1,606.29")).toBeDisabled();
});

test("registration, private assistance and the owner's decision", async ({ page }) => {
  await fits(page, 390);
  const id = await example(page, "restaurant");
  await expect(page.getByRole("dialog")).toContainText("underwriter");
  await button(page, "Create account").click();
  await expect(page).toHaveURL("/?id=" + id + "#register");
  await page.getByLabel("Your name").fill("Mia");
  await page.getByLabel("Email or phone number").fill("mia@example.com");
  await button(page, "Register for updates").click();
  await expect(page.getByText(/Account registered/)).toBeVisible();
  const dashboard = await page.context().newPage();
  await dashboard.goto("/underwriter?application=" + id);
  await button(dashboard, "Suggest reasons with AI").click();
  await expect(dashboard.getByText(/Rule-based review/)).toBeVisible();
  await expect(dashboard.getByLabel(/Note to customer/)).toHaveValue("");
  await button(dashboard, "Preview offer").click();
  await button(dashboard, "Send offer").click();
  await expect(page.getByText("Offer ready")).toBeVisible({timeout:12000});
  await expect(page.getByText(/Delivery unavailable/)).toBeVisible();
  await expect(page.getByText(/Rule-based review/)).toHaveCount(0);
  await dashboard.close();
});

test("browser Back restores answers and dashboard Back closes review", async ({ page }) => {
  const id = await example(page, "restaurant");
  await button(page, "Create account").click();
  await expect(page.getByLabel("Your name")).toBeVisible();
  await page.goBack();
  await expect(page).toHaveURL("/?id=" + id);
  await page.goBack();
  await expect(page).toHaveURL("/#formCard");
  await expect(page.getByLabel("Business type")).toHaveValue("restaurant");
  await page.goForward();
  await expect(page.getByText("Review required")).toBeVisible();
  await button(page, "Underwriter").click();
  await page.getByRole("searchbox").fill(id);
  await button(page, "Review application #" + id).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.goBack();
  await expect(page.getByRole("dialog")).toBeHidden();
  await expect(page).toHaveURL("/underwriter");
});
