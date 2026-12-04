import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App.jsx";

// The API is faked: a few role families, nothing else.
const FAMILIES = [{ id: "web_development", name: "Web Development", jobs: 1000 }, { id: "data_analysis", name: "Data Analysis", jobs: 600 }];
function fakeFetch(url) {
  const body = url.startsWith("/api/families") ? FAMILIES
    : url.startsWith("/api/market") ? { family: "web_development", name: "Web Development", jobs: 1000, skills: [{ skill: "React", type: "tool", share: 0.6 }] }
    : url.startsWith("/api/catalogue/stats") ? { verified_links: 125 }
    : {};
  return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(body) });
}

beforeEach(() => {
  vi.stubGlobal("fetch", vi.fn(fakeFetch));
  vi.stubGlobal("IntersectionObserver", class { observe() {} disconnect() {} });
  vi.stubGlobal("matchMedia", () => ({ matches: false, addEventListener() {}, removeEventListener() {} }));
  window.scrollTo = () => {};
  localStorage.clear();
  document.documentElement.dataset.theme = "light";
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); window.location.hash = ""; });

describe("App", () => {
  it("shows the landing page at #/", async () => {
    window.location.hash = "#/";
    render(<App />);
    expect(await screen.findByRole("heading", { level: 1, name: /Find the jobs your resume is/ })).toBeTruthy();
    expect(await screen.findByText("1,600")).toBeTruthy(); // job total from the (fake) API
  });

  it("shows the log-in page and checks the email", async () => {
    window.location.hash = "#/login";
    render(<App />);
    expect(await screen.findByText(/Log in to your/)).toBeTruthy();
    const submit = screen.getAllByRole("button", { name: "Log in" }).find((b) => b.closest("form"));
    await act(async () => { fireEvent.submit(submit.closest("form")); });
    expect(await screen.findByText("Please enter a valid email.")).toBeTruthy();
  });

  it("switches to dark mode and remembers it", async () => {
    window.location.hash = "#/";
    render(<App />);
    const toggle = await screen.findByRole("button", { name: "Switch to dark mode" });
    await act(async () => { fireEvent.click(toggle); });
    expect(document.documentElement.dataset.theme).toBe("dark");
    expect(localStorage.getItem("careerai.theme")).toBe("dark");
  });
});
