import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  MapPin,
  ChevronDown,
  ArrowUpRight,
  ArrowUp,
  History,
  ShoppingBag,
  Plus,
  Minus,
  UserRound,
  SlidersHorizontal,
  Sparkles,
  Flame,
  Leaf,
  Clock3,
  IndianRupee,
  IceCreamBowl,
  ShieldCheck,
  Star,
  Trash2,
  ChevronRight,
  ListChecks,
  RotateCcw,
  UtensilsCrossed,
} from "lucide-react";
import {
  request,
  start,
  defaults,
  diets,
  label,
  money,
  type Profile,
} from "./api";
import { chat, type Cart, type Order, type Entry, type Dish } from "./commerce";
import { Sheet, ProfilePanel } from "./ProfilePanel";
import "@fontsource-variable/dm-sans";
import "@fontsource-variable/fraunces";
import "@fontsource-variable/fraunces/wght-italic.css";
import "./style.css";

const stages = [
  "PLACED",
  "ACCEPTED",
  "PREPARING",
  "OUT_FOR_DELIVERY",
  "DELIVERED",
];
const empty: Cart = {
  items: [],
  version: 0,
  total: 0,
  eta_minutes: 0,
  conflicts: [],
};
const samples = [
  {
    icon: Flame,
    title: "Spicy & speedy",
    text: "Something spicy under ₹300 in 30 minutes, no peanuts",
    color: "red",
  },
  {
    icon: Leaf,
    title: "Light lunch",
    text: "Find me a light Jain lunch, gluten free",
    color: "green",
  },
  {
    icon: IceCreamBowl,
    title: "Sweet tooth",
    text: "A dessert under ₹150",
    color: "pink",
  },
];
function Welcome({
  ask,
  disabled,
}: {
  ask: (s: string) => void;
  disabled: boolean;
}) {
  return (
    <div className="welcome">
      <div className="hero">
        <div>
          <div className="kicker">
            <Sparkles size={15} fill="currentColor" /> Ask Genie
          </div>
          <h1>
            What are you
            <br />
            <em>craving today?</em>
          </h1>
          <p>Tell me what you like, your budget or how soon you want it.</p>
        </div>
        <img
          className="thali"
          src="/thali.svg"
          alt="Illustrated thali with paneer, roti, rice and raita"
        />
      </div>
      <div className="prompts">
        <h3>Try asking</h3>
        {samples.map(({ icon: Icon, title, text, color }) => (
          <button
            className="prompt"
            key={title}
            disabled={disabled}
            onClick={() => ask(text)}
          >
            <span className={"dish-icon " + color}>
              <Icon size={21} />
            </span>
            <span>{text}</span>
            <ArrowUpRight size={18} className="ml-auto shrink-0" />
          </button>
        ))}
      </div>
    </div>
  );
}

function Meal({ d }: { d: Dish }) {
  return (
    <div className="meal">
      <strong>
        <i className={"dot " + d.veg_type} />
        {d.name}
      </strong>
      <span className="meta">
        {d.restaurant && d.restaurant + " · "}
        {d.id} · {d.jain_friendly ? "Jain" : d.veg_type} · spice {d.spice_level}
        /5
      </span>
      <span className="meta">
        {d.allergens.length
          ? "Lists " + d.allergens.map(label).join(", ")
          : "No listed allergens"}
      </span>
    </div>
  );
}
type Ask = (text: string, display?: string) => void;
function CartBody({
  cart,
  send,
  busy,
}: {
  cart: Cart;
  send: Ask;
  busy: boolean;
}) {
  return (
    <div className="basket">
      <div className="cart-head flex items-center gap-3">
        <ShoppingBag size={21} />
        <h2>Your cart</h2>
        <span className="count">
          {cart.items.reduce((n, d) => n + d.quantity, 0)}
        </span>
      </div>
      {!cart.items.length ? (
        <div className="empty">
          <img src="/bag.svg" alt="" />
          <strong>Nothing in here yet</strong>
          <p>
            Pick a dish with Genie and it’ll
            <br /> show up here.
          </p>
        </div>
      ) : (
        <div className="filled">
          <h4>{cart.restaurant_name}</h4>
          {cart.items.map((d) => (
            <div className="line" key={d.id}>
              <Meal d={d} />
              <div className="flex gap-3 items-center mt-3">
                <div className="stepper">
                  <button
                    aria-label={"Decrease " + d.name}
                    disabled={busy}
                    onClick={() =>
                      send(
                        "set " + d.id + " to " + (d.quantity - 1),
                        "One less " + d.name,
                      )
                    }
                  >
                    {d.quantity === 1 ? (
                      <Trash2 size={15} />
                    ) : (
                      <Minus size={15} />
                    )}
                  </button>
                  <b>{d.quantity}</b>
                  <button
                    aria-label={"Increase " + d.name}
                    disabled={busy}
                    onClick={() =>
                      send(
                        "set " + d.id + " to " + (d.quantity + 1),
                        "One more " + d.name,
                      )
                    }
                  >
                    <Plus size={15} />
                  </button>
                </div>
                <span className="meta">× {money(d.price)}</span>
                <b className="ml-auto">{money(d.line_total)}</b>
              </div>
            </div>
          ))}
          <div className="flex justify-between mt-5">
            <strong>Total</strong>
            <strong>{money(cart.total)}</strong>
          </div>
          {cart.conflicts.length > 0 && (
            <p role="alert">{cart.conflicts.join(", ")}</p>
          )}
          <button
            disabled={busy || cart.conflicts.length > 0}
            className="primary w-full mt-4"
            onClick={() => send("Review order")}
          >
            Review order <ChevronRight size={17} />
          </button>
        </div>
      )}
    </div>
  );
}
function Preferences({ p, open }: { p: Profile; open: () => void }) {
  return (
    <section className="prefs">
      <div className="flex items-center justify-between">
        <h3>Food preferences</h3>
        <button className="link" onClick={open}>
          Edit
        </button>
      </div>
      <div>
        <Leaf />
        {diets[p.diet]}
      </div>
      <div>
        <ShieldCheck />
        {p.allergens.length
          ? "Avoid " + p.allergens.map(label).join(", ")
          : "No exclusions set"}
      </div>
      <div>
        <IndianRupee />
        {p.budget ? money(p.budget) + " per order" : "No budget set"}
      </div>
    </section>
  );
}
function Bubble({
  entry,
  send,
  active,
}: {
  entry: Entry;
  send: Ask;
  active: boolean;
}) {
  const r = entry.result;
  if (entry.user) return <div className="mine">{entry.text}</div>;
  return (
    <div className="answer">
      <img src="/genie.svg" alt="Genie" />
      <div className="grow min-w-0">
        <strong>Genie</strong>
        {!!entry.tools?.length && (
          <details>
            <summary>
              <ListChecks size={15} />
              {entry.tools.length} tool{" "}
              {entry.tools.length === 1 ? "call" : "calls"}
              <ChevronDown size={14} />
            </summary>
            {entry.tools.map((t, i) => (
              <code key={i}>
                {i + 1} · {t}
              </code>
            ))}
            {r?.mode && (
              <small>
                {r.mode === "model"
                  ? "Model-assisted search"
                  : r.mode === "fallback"
                    ? "Local fallback"
                    : "Local rules"}{" "}
                · MCP
              </small>
            )}
          </details>
        )}
        <p>{entry.text || "Checking…"}</p>
        {r?.choices?.map((d) => (
          <button
            key={d.id}
            disabled={!active}
            className="choice"
            onClick={() => send("Choose " + d.id, "Choose " + d.name)}
          >
            <Meal d={d} />
            <span className="flex items-center gap-1 meta mt-2">
              <Star size={14} fill="#eeb048" color="#d28c0c" />
              {d.rating}
              <Clock3 size={14} className="ml-2" />
              {d.eta_minutes} min{" "}
              <strong className="ml-auto">
                {r.quantity && r.quantity > 1 ? r.quantity + " × " : ""}
                {money(d.price)}
              </strong>
              {active && <Plus size={18} />}
            </span>
          </button>
        ))}
        {r?.preview && (
          <div className="preview">
            {r.preview.items.map((i) => (
              <div className="flex gap-2 justify-between mb-2" key={i.id}>
                <span>
                  {i.quantity} × {i.name} <small>{i.id}</small>
                </span>
                <b className="whitespace-nowrap">{money(i.line_total)}</b>
              </div>
            ))}
            <p className="meta">
              {r.preview.destination} · {r.preview.eta_minutes} min ·{" "}
              {money(r.preview.total)}
            </p>
            <details>
              <summary>
                Why this meal? <ChevronDown size={14} />
              </summary>
              {r.preview.items.map((i) => (
                <div key={i.id} className="mt-2">
                  <Meal d={i} />
                  <span className="meta">
                    {i.rating} stars · {i.prep_minutes} min prep +{" "}
                    {i.eta_minutes - i.prep_minutes} min travel ·{" "}
                    {money(i.price)} each
                  </span>
                </div>
              ))}
            </details>
            {active && (
              <div className="flex items-center gap-4 mt-4 flex-wrap">
                <button className="primary" onClick={() => send("Yes")}>
                  {r.kind === "second" ? "Confirm again" : "Place order"} ·{" "}
                  {money(r.preview.total)}
                </button>
                <button className="link" onClick={() => send("No")}>
                  Not now
                </button>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
function Tracker({ o, cancel }: { o: Order; cancel: (id: string) => void }) {
  const stage = stages.indexOf(o.status);
  return (
    <div className="track">
      <div className="flex justify-between gap-1">
        <b>{o.restaurant_name}</b>
        <b>{money(o.total)}</b>
      </div>
      <p className="meta mt-1">
        {o.items.map((i) => i.quantity + " × " + i.name).join(", ")}
      </p>
      <strong className="capitalize flex items-center gap-2 mt-3">
        <Clock3 size={16} />
        {label(o.status.toLowerCase())}
      </strong>
      {stage >= 0 && (
        <div className="progress">
          {stages.map((s, i) => (
            <i key={s} className={i <= stage ? "on" : ""} />
          ))}
        </div>
      )}
      <p className="meta">{o.destination} · Simulation</p>
      {o.can_cancel && (
        <button className="link mt-3" onClick={() => cancel(o.order_id)}>
          Cancel order
        </button>
      )}
    </div>
  );
}

function App() {
  const [p, profile] = useState(defaults),
    [ready, setReady] = useState(false),
    [busy, setBusy] = useState(false),
    [cart, setCart] = useState<Cart>(empty);
  const [modal, show] = useState(""),
    [entries, history] = useState<Entry[]>([]),
    [input, draft] = useState(""),
    [error, fail] = useState("");
  const [orders, update] = useState<Order[]>([]);
  const log = useRef<HTMLDivElement>(null);
  const active = orders.find(
    (o) => o.can_cancel || o.status === "OUT_FOR_DELIVERY",
  );
  async function refresh() {
    const [basket, rows] = await Promise.all([
      request<Cart>("tools/view_cart", {}),
      request<Order[]>("orders"),
    ]);
    setCart(basket);
    update(rows);
  }
  function handle(e: unknown) {
    fail(e instanceof Error ? e.message : "Request failed. Please try again.");
  }
  useEffect(() => {
    start()
      .then(async (data) => {
        profile(data);
        await refresh();
        setReady(true);
      })
      .catch(handle);
  }, []);
  useEffect(() => {
    if (!active) return;
    const timer = window.setInterval(
      () => request<Order[]>("orders").then(update).catch(handle),
      4000,
    );
    return () => clearInterval(timer);
  }, [active?.order_id]);
  useEffect(() => {
    if (log.current) log.current.scrollTop = log.current.scrollHeight;
  }, [entries, busy]);
  const send: Ask = async (text, display) => {
    if (!text.trim() || busy || !ready) return;
    setBusy(true);
    fail("");
    show("");
    draft("");
    const messages = [...entries, { user: true, text: display || text }];
    history([...messages, { text: "" }]);
    try {
      const result = await chat(text, (e) => history([...messages, e]));
      if (result.cart) setCart(result.cart);
      if (result.order || result.kind === "blocked" || result.kind === "error")
        await refresh();
    } catch (e) {
      history([
        ...messages,
        {
          text: "Something interrupted this request. Check your cart before trying again.",
        },
      ]);
      handle(e);
    } finally {
      setBusy(false);
    }
  };
  async function resetChat() {
    setBusy(true);
    try {
      await request("chat", undefined, "DELETE");
      history([]);
      draft("");
      await refresh();
    } catch (e) {
      handle(e);
    } finally {
      setBusy(false);
    }
  }
  async function cancel(id: string) {
    try {
      await request("tools/cancel_order", { order_id: id });
      await refresh();
    } catch (e) {
      handle(e);
    }
  }
  function open(tab: string) {
    fail("");
    show(tab);
    refresh().catch(handle);
  }
  const locked = !ready || busy;
  const saved = async (data: Profile, reset: boolean) => {
    profile(data);
    show("");
    fail("");
    history([]);
    if (reset) {
      setCart(empty);
      update([]);
    }
    await refresh().catch(handle);
  };
  return (
    <div className="shell">
      <header>
        <div className="bar">
          <div className="brand">
            <img src="/genie.svg" alt="" />
            Twiggy<span>Genie</span>
          </div>
          <button
            disabled={locked}
            className="location"
            onClick={() => open("profile")}
          >
            <MapPin size={18} />
            <span>{p.city}</span>
            <ChevronDown size={15} />
          </button>
          <div className="ml-auto flex items-center gap-2 md:gap-5">
            <button
              disabled={locked}
              className="hdr"
              aria-label="Orders"
              onClick={() => open("orders")}
            >
              <History size={19} />
              <span>Orders</span>
              {active && <i />}
            </button>
            <button
              className="mobilecart icon"
              disabled={locked}
              aria-label="Open cart"
              onClick={() => open("cart")}
            >
              <ShoppingBag size={19} />
              {cart.items.length > 0 && <i />}
            </button>
            <button
              className="avatar"
              disabled={locked}
              onClick={() => open("profile")}
              aria-label="Account and preferences"
            >
              <UserRound size={20} />
            </button>
          </div>
        </div>
      </header>
      <main>
        <div className="conversation">
          {entries.length === 0 ? (
            <Welcome ask={send} disabled={locked} />
          ) : (
            <>
              <div className="chat-title">
                <span className="kicker">
                  <Sparkles size={16} />
                  Genie chat
                </span>
                <button disabled={busy} className="quiet" onClick={resetChat}>
                  <RotateCcw size={15} />
                  New chat
                </button>
              </div>
              <div className="messages" ref={log} aria-live="polite">
                {entries.map((e, i) => (
                  <Bubble
                    key={i}
                    entry={e}
                    active={!busy && i === entries.length - 1}
                    send={send}
                  />
                ))}
              </div>
            </>
          )}
          <div className="footer">
            {error && (
              <div role="alert">
                {error}{" "}
                <button className="link" onClick={() => location.reload()}>
                  Reload
                </button>
              </div>
            )}
            <form
              className="composer"
              onSubmit={(e) => {
                e.preventDefault();
                send(input);
              }}
            >
              <button
                type="button"
                disabled={locked}
                className="icon"
                aria-label="Set food preferences"
                onClick={() => open("profile")}
              >
                <SlidersHorizontal size={19} />
              </button>
              <input
                aria-label="Message Genie"
                maxLength={500}
                value={input}
                onChange={(e) => draft(e.target.value)}
                placeholder={
                  busy ? "Genie is working…" : "Ask Genie for a meal…"
                }
              />
              <button
                className="send"
                aria-label="Send"
                disabled={locked || !input.trim()}
              >
                <ArrowUp size={22} strokeWidth={2.4} />
              </button>
            </form>
            <p className="note">
              Simulated ordering · You always confirm before placing an order.
            </p>
          </div>
        </div>
        <aside>
          {active && <Tracker o={active} cancel={cancel} />}
          <CartBody cart={cart} send={send} busy={locked} />
          <Preferences p={p} open={() => open("profile")} />
        </aside>
      </main>
      {modal === "profile" && (
        <ProfilePanel value={p} saved={saved} close={() => show("")} />
      )}
      {modal === "cart" && (
        <Sheet title="Cart" onClose={() => show("")}>
          <CartBody cart={cart} send={send} busy={locked} />
        </Sheet>
      )}
      {modal === "orders" && (
        <Sheet title="Your orders" onClose={() => show("")}>
          {orders.length ? (
            orders.map((o) => (
              <Tracker o={o} key={o.order_id} cancel={cancel} />
            ))
          ) : (
            <div className="empty">
              <UtensilsCrossed />
              <strong>No orders yet</strong>
              <p>Confirmed meals will appear here.</p>
            </div>
          )}
        </Sheet>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
