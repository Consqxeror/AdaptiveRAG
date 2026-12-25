export type ThemePreference = 'light' | 'dark' | 'system';
export function parseTheme(value: unknown): ThemePreference { return value === 'light' || value === 'dark' || value === 'system' ? value : 'system'; }
export function resolveTheme(preference: ThemePreference, systemDark: boolean): 'light' | 'dark' { return preference === 'system' ? (systemDark ? 'dark' : 'light') : preference; }
