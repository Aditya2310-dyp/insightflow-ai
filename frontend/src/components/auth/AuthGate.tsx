import {
  createContext,
  useContext,
  useEffect,
  useState,
  type FormEvent,
  type ReactNode,
} from "react";

import { GoogleLogin } from "@react-oauth/google";
import type { CredentialResponse } from "@react-oauth/google";
import { Activity } from "lucide-react";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

export type AuthenticatedUser = {
  id: string;
  email: string;
  name: string;
  picture?: string | null;
};

type AuthResponse = {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: AuthenticatedUser;
};

type AuthContextType = {
  user: AuthenticatedUser | null;
  logout: () => void;
};

const AuthContext = createContext<AuthContextType | null>(null);

export function useAuth() {
  const context = useContext(AuthContext);

  if (!context) {
    throw new Error("useAuth must be used inside AuthGate.");
  }

  return context;
}

function getStoredUser(): AuthenticatedUser | null {
  try {
    const storedUser = localStorage.getItem("insightflow_user");
    return storedUser ? JSON.parse(storedUser) : null;
  } catch {
    return null;
  }
}

const inputClass =
  "w-full rounded-xl border border-slate-700 bg-[#080D18] px-4 py-3 text-sm text-white outline-none placeholder:text-slate-600 focus:border-blue-500";

type AuthGateProps = {
  children: ReactNode;
};

function AuthGate({ children }: AuthGateProps) {
  const [isAuthenticated, setIsAuthenticated] = useState(
    () => Boolean(localStorage.getItem("insightflow_token"))
  );

  const [user, setUser] = useState<AuthenticatedUser | null>(
    getStoredUser
  );

  const [mode, setMode] = useState<"login" | "signup">("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  function logout() {
    localStorage.removeItem("insightflow_token");
    localStorage.removeItem("insightflow_user");

    setUser(null);
    setIsAuthenticated(false);
  }

  useEffect(() => {
    function handleUnauthorized() {
      setUser(null);
      setIsAuthenticated(false);
      setError("Your session has expired. Please sign in again.");
    }

    window.addEventListener("auth:unauthorized", handleUnauthorized);

    return () => {
      window.removeEventListener(
        "auth:unauthorized",
        handleUnauthorized
      );
    };
  }, []);

  function switchMode(next: "login" | "signup") {
    setMode(next);
    setError("");
    setPassword("");
  }

  // Send credentials to the backend and start the session.
  async function authenticate(
    path: string,
    body: Record<string, string>,
    failureMessage: string
  ) {
    setLoading(true);
    setError("");

    try {
      const apiResponse = await fetch(`${API_BASE_URL}${path}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });

      const data = await apiResponse.json().catch(() => ({}));

      if (!apiResponse.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Please check your details and try again."
        );
      }

      const authData = data as AuthResponse;

      localStorage.setItem("insightflow_token", authData.access_token);
      localStorage.setItem(
        "insightflow_user",
        JSON.stringify(authData.user)
      );

      setUser(authData.user);
      setIsAuthenticated(true);
    } catch (err) {
      setError(
        err instanceof TypeError
          ? "Could not reach the server. Please try again."
          : err instanceof Error
          ? err.message
          : failureMessage
      );
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault();

    if (mode === "login") {
      authenticate(
        "/auth/login",
        { email, password },
        "Sign-in failed."
      );
    } else {
      authenticate(
        "/auth/signup",
        { name, email, password },
        "Sign-up failed."
      );
    }
  }

  function handleGoogleSuccess(response: CredentialResponse) {
    if (!response.credential) {
      setError("Google did not return a valid credential.");
      return;
    }

    authenticate(
      "/auth/google",
      { credential: response.credential },
      "Google authentication failed."
    );
  }

  const isLogin = mode === "login";

  return (
    <AuthContext.Provider value={{ user, logout }}>
      {isAuthenticated ? (
        children
      ) : (
        <div className="flex min-h-screen items-center justify-center bg-[#080D18] px-5 py-10 text-slate-100">
          <div className="w-full max-w-sm rounded-2xl border border-slate-800 bg-[#0D1422] p-8 shadow-2xl">
            <div className="mb-7 flex flex-col items-center text-center">
              <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-600">
                <Activity size={26} className="text-white" />
              </div>

              <h1 className="text-xl font-bold">
                InsightFlow<span className="text-blue-500">.</span>
              </h1>

              <h2 className="mt-5 text-lg font-semibold text-white">
                {isLogin ? "Sign in" : "Create your account"}
              </h2>
            </div>

            <form onSubmit={handleSubmit} className="space-y-3">
              {!isLogin && (
                <input
                  type="text"
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  placeholder="Full name"
                  autoComplete="name"
                  required
                  minLength={2}
                  maxLength={60}
                  className={inputClass}
                />
              )}

              <input
                type="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder="Email"
                autoComplete="email"
                required
                className={inputClass}
              />

              <input
                type="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder={
                  isLogin ? "Password" : "Password (at least 8 characters)"
                }
                autoComplete={isLogin ? "current-password" : "new-password"}
                required
                minLength={isLogin ? 1 : 8}
                maxLength={128}
                className={inputClass}
              />

              {error && (
                <p className="rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-center text-sm text-red-400">
                  {error}
                </p>
              )}

              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-xl bg-blue-600 py-3 text-sm font-semibold text-white transition hover:bg-blue-500 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {loading
                  ? "Please wait..."
                  : isLogin
                  ? "Sign in"
                  : "Create account"}
              </button>
            </form>

            <div className="my-5 flex items-center gap-3 text-xs text-slate-600">
              <div className="h-px flex-1 bg-slate-800" />
              or
              <div className="h-px flex-1 bg-slate-800" />
            </div>

            <div className="flex justify-center">
              <GoogleLogin
                onSuccess={handleGoogleSuccess}
                onError={() =>
                  setError("Google sign-in was unsuccessful.")
                }
                theme="filled_black"
                shape="rectangular"
                size="large"
                text={isLogin ? "signin_with" : "signup_with"}
                width="320"
              />
            </div>

            <p className="mt-6 text-center text-sm text-slate-400">
              {isLogin ? "Don't have an account? " : "Already have an account? "}
              <button
                type="button"
                onClick={() => switchMode(isLogin ? "signup" : "login")}
                className="font-medium text-blue-400 hover:text-blue-300"
              >
                {isLogin ? "Sign up" : "Sign in"}
              </button>
            </p>
          </div>
        </div>
      )}
    </AuthContext.Provider>
  );
}

export default AuthGate;