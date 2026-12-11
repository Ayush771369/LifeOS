const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '/api/v1').replace(/\/$/, '');

interface FastApiValidationItem {
  loc?: Array<string | number>;
  msg?: string;
}

export class ApiError extends Error {
  status: number;
  code: string;
  fieldErrors: Record<string, string>;

  constructor(
    message: string,
    status: number,
    code = 'api_error',
    fieldErrors: Record<string, string> = {},
  ) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.fieldErrors = fieldErrors;
  }
}

export function buildQuery(params: Record<string, string | number | boolean | undefined | null>): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== '') {
      search.set(key, String(value));
    }
  }
  const encoded = search.toString();
  return encoded ? `?${encoded}` : '';
}

export function cleanNullableFields<T extends object>(
  payload: T,
  nullableKeys: ReadonlyArray<keyof T>,
): T {
  const copy = { ...payload };
  for (const key of nullableKeys) {
    if (copy[key] === '') {
      (copy as Record<string, unknown>)[key as string] = null;
    }
  }
  return copy;
}

async function parseErrorResponse(response: Response): Promise<ApiError> {
  const status = response.status;
  try {
    const data = (await response.json()) as {
      detail?: string | FastApiValidationItem[];
      code?: string;
    };
    const code = data.code ?? 'api_error';

    if (typeof data.detail === 'string') {
      return new ApiError(data.detail, status, code);
    }

    if (Array.isArray(data.detail)) {
      const fieldErrors: Record<string, string> = {};
      const messages: string[] = [];
      for (const item of data.detail) {
        const msg = item.msg ?? 'Invalid value';
        messages.push(msg);
        const lastKey = item.loc?.at(-1);
        if (lastKey !== undefined) {
          fieldErrors[String(lastKey)] = msg;
        }
      }
      return new ApiError(
        messages[0] ?? 'Validation failed.',
        status,
        'validation_error',
        fieldErrors,
      );
    }
  } catch {
    // Non-JSON error body
  }

  return new ApiError(`Request failed with status ${status}.`, status);
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body !== undefined && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    throw await parseErrorResponse(response);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}
