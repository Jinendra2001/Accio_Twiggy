import {
  useState,
  useEffect,
  useRef,
  type ReactNode,
  type FormEvent,
} from "react";
import { X, MapPin, LogIn, LogOut } from "lucide-react";
import {
  type Profile,
  account,
  request,
  cities,
  allergies,
  diets,
  label,
} from "./api";

export function Sheet({
  title,
  onClose,
  children,
}: {
  title: string;
  onClose: () => void;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    ref.current?.showModal();
  }, []);
  return (
    <dialog
      aria-label={title}
      ref={ref}
      onCancel={onClose}
      onClick={(e) => {
        if (e.target === ref.current) onClose();
      }}
    >
      <section className="sheet">
        <div className="flex items-center justify-between mb-5">
          <h2>{title}</h2>
          <button className="icon" aria-label="Close" onClick={onClose}>
            <X size={20} />
          </button>
        </div>
        {children}
      </section>
    </dialog>
  );
}
export function ProfilePanel({
  value,
  close,
  saved,
  initial = "profile",
}: {
  value: Profile;
  close: () => void;
  saved: (profile: Profile, reset: boolean) => void;
  initial?: string;
}) {
  const [p, set] = useState(value),
    [mode, tab] = useState(initial),
    [error, fail] = useState(""),
    [busy, spin] = useState(false);
  const guest = sessionStorage.getItem("guest") === "true";
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    spin(true);
    fail("");
    try {
      if (mode === "profile")
        saved(await request<Profile>("profile", p, "PUT"), false);
      else
        saved(
          await account(mode, {
            username: form.get("username"),
            password: form.get("password"),
            ...(mode === "signup" ? { profile: p } : {}),
          }),
          true,
        );
    } catch (e) {
      fail((e as Error).message);
    } finally {
      spin(false);
    }
  }
  return (
    <Sheet
      title={
        mode === "profile"
          ? "Your preferences"
          : mode === "login"
            ? "Welcome back"
            : "Create account"
      }
      onClose={close}
    >
      <form key={mode} onSubmit={submit}>
        {mode === "profile" ? (
          <>
            <label>
              Deliver in
              <select
                value={p.city}
                onChange={(e) =>
                  set({
                    ...p,
                    city: e.target.value,
                    address: "",
                    lat: null,
                    lng: null,
                  })
                }
              >
                {cities.map((c) => (
                  <option key={c}>{c}</option>
                ))}
              </select>
            </label>
            <label>
              Delivery address
              <input
                value={p.address}
                maxLength={240}
                placeholder="Optional street address"
                onChange={(e) =>
                  set({ ...p, address: e.target.value, lat: null, lng: null })
                }
              />
            </label>
            <button
              type="button"
              className="link flex gap-2 items-center"
              onClick={() =>
                navigator.geolocation.getCurrentPosition(
                  (pos) =>
                    set({
                      ...p,
                      lat: pos.coords.latitude,
                      lng: pos.coords.longitude,
                    }),
                  () =>
                    fail(
                      "Location unavailable. You can use the city estimate.",
                    ),
                )
              }
            >
              <MapPin size={15} />
              {p.lat !== null
                ? "Location set for delivery time"
                : "Use my location for delivery time"}
            </button>
            <p className="hint mt-2">
              Without coordinates, delivery times use a city estimate.
            </p>
            <div className="grid grid-cols-2 gap-3 mt-5">
              <label>
                Diet
                <select
                  value={p.diet}
                  onChange={(e) => set({ ...p, diet: e.target.value })}
                >
                  {Object.entries(diets).map(([k, v]) => (
                    <option key={k} value={k}>
                      {v}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Budget in ₹
                <input
                  placeholder="No limit"
                  type="number"
                  min="1"
                  max="10000000"
                  value={p.budget ?? ""}
                  onChange={(e) =>
                    set({
                      ...p,
                      budget: e.target.value ? Number(e.target.value) : null,
                    })
                  }
                />
              </label>
            </div>
            <fieldset>
              <legend>Allergens to avoid</legend>
              <div className="flex flex-wrap gap-2 mt-2">
                {allergies.map((a) => (
                  <button
                    key={a}
                    className="chip capitalize"
                    type="button"
                    aria-pressed={p.allergens.includes(a)}
                    onClick={() =>
                      set({
                        ...p,
                        allergens: p.allergens.includes(a)
                          ? p.allergens.filter((t) => t !== a)
                          : [...p.allergens, a],
                      })
                    }
                  >
                    {label(a)}
                  </button>
                ))}
              </div>
            </fieldset>
            <p className="hint mt-2">
              Matches use listed allergen tags. Ingredient lists are
              unavailable.
            </p>
          </>
        ) : (
          <>
            <label>
              Username
              <input
                required
                minLength={3}
                autoComplete="username"
                name="username"
                pattern="[A-Za-z0-9@._+\-]{3,100}"
              />
            </label>
            <label>
              Password
              <input
                required
                minLength={8}
                type="password"
                name="password"
                autoComplete={
                  mode === "login" ? "current-password" : "new-password"
                }
              />
            </label>
            <p className="hint">
              {mode === "signup"
                ? "Your current preferences will be saved. Your new cart starts empty."
                : "Signing in switches to your saved cart and orders."}
            </p>
          </>
        )}
        {error && <p role="alert">{error}</p>}
        <button className="primary mt-5 w-full" disabled={busy}>
          {mode === "profile"
            ? "Save preferences"
            : mode === "login"
              ? "Sign in"
              : "Create account"}
        </button>
      </form>
      <div className="flex gap-4 justify-center mt-5">
        {guest && mode !== "login" && (
          <button className="link flex gap-2" onClick={() => tab("login")}>
            <LogIn size={17} />
            Sign in
          </button>
        )}
        {guest && mode !== "signup" && (
          <button className="link" onClick={() => tab("signup")}>
            Create account
          </button>
        )}
        {!guest && (
          <button
            className="link flex gap-2"
            onClick={() => {
              sessionStorage.removeItem("twiggy");
              location.reload();
            }}
          >
            <LogOut size={17} />
            Sign out
          </button>
        )}
      </div>
    </Sheet>
  );
}
