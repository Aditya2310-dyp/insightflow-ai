
import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";

import { GoogleLogin } from "@react-oauth/google";
import type { CredentialResponse } from "@react-oauth/google";
import { Activity, BarChart3, FileText, MessageSquareText, ShieldCheck, Upload } from "lucide-react";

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
      setError("Your session has expired . Please sign in again")
    }

    window.addEventListener("auth:unauthorized", handleUnauthorized);

    return () => {
      window.removeEventListener(
        "auth:unauthorized",
        handleUnauthorized
      );
    };
  }, []);

  async function handleGoogleSuccess(
    response: CredentialResponse
  ) {
    if (!response.credential) {
      setError("Google did not return a valid credential.");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const apiResponse = await fetch(
        `${API_BASE_URL}/auth/google`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            credential: response.credential,
          }),
        }
      );

      const data = await apiResponse.json();

      if (!apiResponse.ok) {
        throw new Error(
          data.detail || "Google authentication failed."
        );
      }

      const authData = data as AuthResponse;

      localStorage.setItem(
        "insightflow_token",
        authData.access_token
      );

      localStorage.setItem(
        "insightflow_user",
        JSON.stringify(authData.user)
      );

      setUser(authData.user);
      setIsAuthenticated(true);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Something went wrong during sign-in."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <AuthContext.Provider value={{ user, logout }}>
      {isAuthenticated ? (
        children
      ) : (
        <div className="flex min-h-screen items-center justify-center bg-[#080D18] px-5 text-slate-100">
          <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-[#0D1422] p-8 shadow-2xl">
            <div className="mb-8 flex flex-col items-center text-center">
              <div className="mb-5 flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-600">
                <Activity size={30} className="text-white" />
              </div>

              <h1 className="text-2xl font-bold">
                InsightFlow<span className="text-blue-500">.</span>
              </h1>

              <p className="mt-2 text-sm text-slate-400">
                AI-powered data analytics platform
              </p>
            </div>

            <div className="mb-7 text-center">
              <h2 className="text-xl font-semibold text-white">
                Sign in or create your account
              </h2>

              <p className="mt-2 text-sm text-slate-400">
                Already have an account? Continue with Google to open your
                workspace. New here? Your account is created automatically
                the first time you sign in.
              </p>
            </div>

            <ul className="mb-7 space-y-3 rounded-xl border border-slate-800 bg-[#080D18] p-4 text-sm text-slate-300">
              {[
                [Upload, "Upload and clean CSV or Excel data"],
                [MessageSquareText, "Ask questions in plain English"],
                [BarChart3, "Build charts from your data"],
                [FileText, "Export reports as PDF or Excel"],
              ].map(([Icon, text]) => {
                const FeatureIcon = Icon as typeof Upload;

                return (
                  <li key={text as string} className="flex items-center gap-3">
                    <FeatureIcon size={17} className="text-blue-400" />
                    {text as string}
                  </li>
                );
              })}
            </ul>

            <div className="flex justify-center">
              {loading ? (
                <p className="text-sm text-blue-400">
                  Signing you in...
                </p>
              ) : (
                <GoogleLogin
                  onSuccess={handleGoogleSuccess}
                  onError={() =>
                    setError("Google sign-in was unsuccessful.")
                  }
                  theme="filled_black"
                  shape="rectangular"
                  size="large"
                  text="continue_with"
                  width="300"
                />
              )}
            </div>

            {error && (
              <p className="mt-5 rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-center text-sm text-red-400">
                {error}
              </p>
            )}

            <div className="mt-8 flex items-center justify-center gap-2 text-xs text-slate-500">
              <ShieldCheck size={15} />
              Secure Google authentication
            </div>
              <p className="mt-3 text-center text-xs text-slate-600">
              We only receive your name, email and profile picture. Your
              datasets are private to your account.
            </p>
          </div>
        </div>
      )}
    </AuthContext.Provider>
  );
}

export default AuthGate;
