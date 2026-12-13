import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { apiRequest, ApiClientError } from "../api/client";

export function VerifyEmailPage() {
  const [params] = useSearchParams();
  const uid = params.get("uid") ?? "";
  const token = params.get("token") ?? "";
  const [status, setStatus] = useState<"verifying" | "success" | "error">("verifying");
  const [message, setMessage] = useState("Verifying your email...");

  useEffect(() => {
    if (!uid || !token) {
      setStatus("error");
      setMessage("Missing verification parameters.");
      return;
    }
    apiRequest("/auth/verify-email/", {
      method: "POST",
      body: JSON.stringify({ uid, token }),
    })
      .then(() => {
        setStatus("success");
        setMessage("Your email has been verified!");
      })
      .catch((err) => {
        setStatus("error");
        setMessage(err instanceof ApiClientError ? err.message : "Verification failed.");
      });
  }, [uid, token]);

  return (
    <div className="min-h-screen flex items-center justify-center px-4">
      <div className="w-full max-w-md rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-8 text-center space-y-4">
        <h1 className="text-2xl font-bold">Email Verification</h1>
        <p className={`text-sm ${status === "error" ? "text-red-500" : "text-emerald-600"}`}>{message}</p>
        <Link to="/dashboard" className="inline-block rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white">
          Go to Dashboard
        </Link>
      </div>
    </div>
  );
}
