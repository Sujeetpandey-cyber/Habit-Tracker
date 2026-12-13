import { apiRequest } from "../../api/client";
import { AuthResponseData, UserProfile } from "./types";

export const authApi = {
  register: (payload: {
    email: string;
    password: string;
    first_name?: string;
    last_name?: string;
    timezone?: string;
  }) => apiRequest<AuthResponseData>("/auth/register/", { method: "POST", body: JSON.stringify(payload) }),

  login: (payload: { email: string; password: string }) =>
    apiRequest<AuthResponseData>("/auth/login/", { method: "POST", body: JSON.stringify(payload) }),

  logout: (refresh: string | null) =>
    apiRequest<null>("/auth/logout/", { method: "POST", body: JSON.stringify({ refresh: refresh ?? "" }) }),

  getProfile: () => apiRequest<UserProfile>("/auth/profile/"),

  updateProfile: (payload: Partial<Pick<UserProfile, "first_name" | "last_name" | "timezone" | "theme" | "preferred_language">>) =>
    apiRequest<UserProfile>("/auth/profile/", { method: "PATCH", body: JSON.stringify(payload) }),

  uploadAvatar: (file: File) => {
    const formData = new FormData();
    formData.append("avatar", file);
    return apiRequest<UserProfile>("/auth/profile/avatar/", { method: "POST", body: formData });
  },

  deleteAvatar: () => apiRequest<UserProfile>("/auth/profile/avatar/", { method: "DELETE" }),

  exportAccountData: () => apiRequest<{ profile: UserProfile }>("/auth/export/"),

  requestPasswordReset: (email: string) =>
    apiRequest<null>("/auth/password-reset/", { method: "POST", body: JSON.stringify({ email }) }),

  confirmPasswordReset: (payload: { uid: string; token: string; new_password: string }) =>
    apiRequest<null>("/auth/password-reset/confirm/", { method: "POST", body: JSON.stringify(payload) }),

  changePassword: (payload: { current_password: string; new_password: string }) =>
    apiRequest<null>("/auth/change-password/", { method: "POST", body: JSON.stringify(payload) }),

  deleteAccount: (password: string) =>
    apiRequest<null>("/auth/account/", { method: "DELETE", body: JSON.stringify({ password }) }),
};
