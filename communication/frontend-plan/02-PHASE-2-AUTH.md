# Phase 2 — Authentication Flow

> Wire login and register pages to the real backend. Establish the JWT auth lifecycle.

## Overview

This phase rewrites 3 files and updates 1 file. After this phase, the app uses real JWT authentication — no more mock login. The login/register pages look identical but now hit `POST /auth/login` and `POST /auth/register`.

## Steps

### Step 2.1 — Rewrite `src/routes/__root.tsx`

Wrap the app in `AuthProvider`. Add a loading spinner during token validation on boot.

**Changes:**
1. Remove `import { reportLovableError }` (deleted in Phase 1)
2. Add `import { AuthProvider } from "@/contexts/AuthContext"`
3. Wrap `<Outlet />` and `<Toaster />` inside `<AuthProvider>`
4. The `ErrorComponent` should just use `console.error(error)` instead of `reportLovableError`

**Key structure:**
```tsx
function RootComponent() {
  return (
    <AuthProvider>
      <Outlet />
      <Toaster theme="dark" position="top-right" richColors />
    </AuthProvider>
  );
}
```

**Verify:** App boots, no console errors about missing imports.

---

### Step 2.2 — Rewrite `src/routes/login.tsx`

Replace mock `actions.login()` with real `useAuth().login()`.

**Changes:**
1. Remove import of `actions` from `@/lib/store`
2. Add `import { useAuth } from "@/contexts/AuthContext"`
3. Get `login` function from `useAuth()` hook
4. Update `onSubmit`:
   - Call `await login(email, password)` (async, not sync)
   - Wrap in try/catch — show `toast.error(err.message)` on failure
   - Navigate to `/projects` on success
5. Update default credentials: `owner@demo.com` / `pass123` (was `demo1234`)
6. Add `loading` state that disables button during API call
7. Add a small loading spinner on the button when loading

**Key change in onSubmit:**
```tsx
async function onSubmit(e: React.FormEvent) {
  e.preventDefault();
  setLoading(true);
  try {
    await login(email, password);
    toast.success("Welcome back");
    navigate({ to: "/projects" });
  } catch (err) {
    toast.error(err instanceof Error ? err.message : "Login failed");
  } finally {
    setLoading(false);
  }
}
```

**Verify:** Type `owner@demo.com` / `pass123` → click Sign in → loading spinner → redirect to `/projects` → header shows user name.

---

### Step 2.3 — Rewrite `src/routes/register.tsx`

Replace mock `actions.register()` with real `useAuth().register()`.

**Changes:**
1. Remove import of `actions, type Role` from `@/lib/store`
2. Add `import { useAuth } from "@/contexts/AuthContext"`
3. Get `register` function from `useAuth()` hook
4. Update `submit`:
   - Call `await register(name, email, password, role)` (async)
   - Wrap in try/catch — show `toast.error()` on failure
   - Navigate to `/projects` on success
5. Add `loading` state

**Verify:** Fill form → Create account → redirect to `/projects` → header shows new user.

---

### Step 2.4 — Update `src/components/AppHeader.tsx`

Replace mock store user lookup with auth context.

**Changes:**
1. Remove import of `actions, selectCurrentUser, useStore` from `@/lib/store`
2. Add `import { useAuth } from "@/contexts/AuthContext"`
3. Replace `const user = useStore(selectCurrentUser)` with `const { user, logout } = useAuth()`
4. Replace `actions.logout()` in the logout button with `logout()`
5. The rest of the JSX stays identical — same layout, same styling

**Verify:** Header shows user name and role → click logout → redirect to login → header shows Sign in/Get started buttons.

---

## Auth Flow Summary

```
App boot
  ↓
AuthProvider mounts
  ↓
Check localStorage for token
  ↓
Token exists? ──── No ──→ isLoading=false, user=null → redirect to /login
  ↓ Yes
GET /auth/me
  ↓
Success? ──── No ──→ Clear token, isLoading=false, user=null → redirect to /login
  ↓ Yes
Set user, isLoading=false → App renders normally
```

## Verification Checklist

- [ ] `npx tsc --noEmit` — zero errors
- [ ] Fresh browser → redirect to `/login`
- [ ] Login as `owner@demo.com` / `pass123` → redirect to `/projects` → header shows "Amir" (or whatever the seeded user name is)
- [ ] Refresh page → stays logged in (token validated via `/auth/me`)
- [ ] Logout → redirect to `/login` → token cleared
- [ ] Register new account → redirect to `/projects` → header shows new user
- [ ] Invalid credentials → error toast, stays on login page
- [ ] Console shows no errors
