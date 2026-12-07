import { describe, it, expect, beforeEach } from "vitest";
import reducer, { authSuccess, tokensRefreshed } from "./authSlice";

const base = { user: null, token: null, isAuthenticated: false };

describe("authSlice token handling", () => {
  beforeEach(() => localStorage.clear());

  it("stores the token pair on sign-in", () => {
    const tokens = { access: "a1", refresh: "r1" };
    const state = reducer(base, authSuccess({ user: { id: 1 }, token: tokens }));
    expect(state.token).toEqual(tokens);
    expect(JSON.parse(localStorage.getItem("token"))).toEqual(tokens);
  });

  it("keeps the rotated tokens when only the user is refreshed", () => {
    const rotated = { access: "a2", refresh: "r2" };
    localStorage.setItem("token", JSON.stringify(rotated));
    const before = { ...base, token: rotated, isAuthenticated: true };
    const state = reducer(before, authSuccess({ user: { id: 1, display_name: "New" } }));
    expect(state.token).toEqual(rotated);
    expect(JSON.parse(localStorage.getItem("token"))).toEqual(rotated);
    expect(state.user.display_name).toBe("New");
  });

  it("tokensRefreshed updates the stored token in state", () => {
    const state = reducer(base, tokensRefreshed({ access: "a3", refresh: "r3" }));
    expect(state.token).toEqual({ access: "a3", refresh: "r3" });
  });
});
