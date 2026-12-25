import { token } from "./api";
export type Dish = {
  id: string;
  name: string;
  restaurant: string;
  veg_type: string;
  allergens: string[];
  jain_friendly: boolean;
  quantity: number;
  line_total: number;
  price: number;
  eta_minutes: number;
  prep_minutes: number;
  spice_level: number;
  rating: number;
};
export type Cart = {
  items: Dish[];
  total: number;
  version: number;
  restaurant_name?: string;
  eta_minutes: number;
  conflicts: string[];
};
export type Order = Cart & {
  status: string;
  order_id: string;
  placed_at: string;
  can_cancel: boolean;
  destination: string;
};
export type ResponseData = {
  kind: string;
  text: string;
  choices?: Dish[];
  cart?: Cart;
  preview?: Order;
  order?: Order;
  quantity?: number;
  mode?: string;
};
export type Entry = {
  user?: boolean;
  text: string;
  tools?: string[];
  result?: ResponseData;
};
export async function chat(message: string, progress: (e: Entry) => void) {
  const response = await fetch("/api/chat", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: "Bearer " + token(),
    },
    body: JSON.stringify({ message }),
  });
  if (!response.ok || !response.body)
    throw Error(
      response.status === 401
        ? "Your session expired. Reload to sign in again."
        : "I couldn’t send that. Please try again.",
    );
  const stream = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "",
    text = "",
    result: ResponseData | undefined;
  const tools: string[] = [];
  while (true) {
    const next = await stream.read();
    if (next.done) break;
    buffer += next.value;
    const lines = buffer.split("\n");
    buffer = lines.pop() || "";
    for (const line of lines) {
      if (!line.startsWith("data: ")) continue;
      const event = JSON.parse(line.slice(6));
      if (event.type === "tool") tools.push(event.name);
      if (event.type === "text") text += event.value;
      if (event.type === "done") {
        result = event;
        text = event.text;
      }
      progress({ text, tools: [...tools], result });
    }
  }
  if (!result)
    throw Error("Connection interrupted. Check your cart before retrying.");
  return result;
}
