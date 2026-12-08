export interface AuthUser {
  id: number;
  email: string;
  full_name: string;
  phone: string | null;
  country: string | null;
  status: string;
  email_verified: boolean;
  phone_verified?: boolean;
  kyc_status?: string;
  roles: string[];
  last_login_at: string | null;
  created_at: string;
}

export interface UserProfile {
  user_id: number;
  first_name: string | null;
  last_name: string | null;
  display_name: string | null;
  date_of_birth?: string | null;
  country_code: string | null;
  nationality?: string | null;
  state?: string | null;
  city?: string | null;
  postal_code?: string | null;
  residential_address?: string | null;
  preferred_language: string;
  timezone: string;
  avatar_url: string | null;
  profile_photo_reference?: string | null;
}

export interface CombinedProfile {
  user: AuthUser;
  profile: UserProfile;
  photo_endpoint: string | null;
  verification_level: string;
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
  dev_verification_otp?: string | null;
  otp_expires_in_seconds?: number;
  resend_cooldown_seconds?: number;
}

export interface AuthMessageResponse {
  message: string;
  dev_token?: string | null;
  dev_otp?: string | null;
  cooldown_seconds?: number | null;
}

export interface GoogleOAuthStatus {
  enabled: boolean;
  message: string;
}
