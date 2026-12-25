export type Profile = {
  city: string;
  diet: string;
  allergens: string[];
  address: string;
  budget: number | null;
  lat: number | null;
  lng: number | null;
};
export const defaults: Profile = {
  city: "Bengaluru",
  diet: "veg",
  allergens: [],
  address: "",
  budget: null,
  lat: null,
  lng: null,
};
export const cities = [
  "Bengaluru",
  "Mumbai",
  "Delhi",
  "Hyderabad",
  "Chennai",
  "Pune",
];
export const diets: Record<string, string> = {
  veg: "Vegetarian",
  jain: "Jain",
  eggetarian: "Eggetarian",
  nonveg: "Non-vegetarian",
};
export const allergies = [
  "dairy",
  "egg",
  "gluten",
  "peanut",
  "shellfish",
  "soy",
  "tree_nut",
];
export const label = (s: string) => s.replaceAll("_", " ");
export const money = (n: number) => "₹" + n.toLocaleString("en-IN");
export const token = () => sessionStorage.getItem("twiggy") || "";
export async function request<T>(
  path: string,
  body?: unknown,
  method = body === undefined ? "GET" : "POST",
): Promise<T> {
  const r = await fetch("/api/" + path, {
    method,
    headers: {
      "Content-Type": "application/json",
      Authorization: "Bearer " + token(),
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!r.ok) {
    const detail = await r.json().catch(() => ({}));
    if (r.status === 401 && path !== "login") {
      sessionStorage.removeItem("twiggy");
    }
    throw Error(
      typeof detail.detail === "string"
        ? detail.detail
        : detail.detail?.[0]?.msg || "Something went wrong. Please try again.",
    );
  }
  return r.json();
}
export async function account(action: string, body: unknown) {
  const response = await request<{ token: string }>(action, body);
  sessionStorage.setItem("twiggy", response.token);
  sessionStorage.setItem("guest", String(action === "eval/token"));
  return request<Profile>("profile");
}
export async function start() {
  if (token()) {
    try {
      return await request<Profile>("profile");
    } catch (e) {
      if (token()) throw e;
    }
  }
  return account("eval/token", defaults);
}
