export interface AuthUser {
  id: number;
  email: string;
  full_name: string;
  phone: string | null;
  country: string | null;
  status: string;
  email_verified: boolean;
  roles: string[];
  last_login_at: string | null;
  created_at: string;
}

export interface UserProfile {
  user_id: number;
  first_name: string | null;
  last_name: string | null;
  display_name: string | null;
  country_code: string | null;
  preferred_language: string;
  timezone: string;
  avatar_url: string | null;
}

export interface UserSettings {
  language: string;
  timezone: string;
  display_currency: string;
  theme: string;
  notification_preferences: {
    email_notifications: boolean;
    security_alerts: boolean;
    account_updates: boolean;
  };
}

export interface TradingAccount {
  id: number;
  user_id: number;
  account_number: string;
  account_type: "DEMO" | "REAL";
  currency: string;
  balance: string;
  status: string;
  is_active: boolean;
  is_default: boolean;
  real_trading_enabled: boolean;
  created_at: string;
}

export interface SessionInfo {
  id: number;
  device_info: string | null;
  ip_address: string | null;
  remember_me: boolean;
  expires_at: string;
  created_at: string;
  is_current: boolean;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
}

export interface RegisterResponse {
  message: string;
  user_id: number;
  email: string;
  status: string;
  email_verified: boolean;
  dev_verification_token?: string | null;
}
