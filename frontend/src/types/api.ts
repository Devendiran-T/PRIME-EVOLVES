export interface ApiErrorPayload {
  error_code: string;
  message: string;
  request_id?: string | null;
  details?: unknown;
}
