export type ThemePreference = "light" | "dark" | "system";

export interface UserProfile {
  user_id: string;
  email: string;
  first_name: string;
  last_name: string;
  email_verified: boolean;
  is_staff: boolean;
  date_joined: string;
  avatar_url: string | null;
  timezone: string;
  theme: ThemePreference;
  preferred_language: string;
  created_at: string;
  updated_at: string;
}

export interface AuthResponseData {
  access: string;
  refresh: string;
  user: UserProfile;
}
