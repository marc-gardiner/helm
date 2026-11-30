// Home: what needs attention. (Placeholder until task 1.6 fills the panels.)
import { clear, el } from "../lib.js";

export const nav = { title: "Home", order: 0 };

export async function render(main, _args, app) {
  const c = app.meta.config;
  clear(main,
    el("h1", "Home"),
    el("p", `Config ${c.label} (${c.path}), as of ${c.today}. Reports are read from ${c.output_dir}.`),
  );
}
