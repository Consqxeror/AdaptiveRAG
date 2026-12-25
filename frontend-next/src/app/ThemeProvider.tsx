import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import { parseTheme, resolveTheme, type ThemePreference } from './theme';
const key = 'adaptive-next-theme';
const ThemeContext = createContext<{preference: ThemePreference; setPreference: (value: ThemePreference) => void} | null>(null);
export function ThemeProvider({children}: {children: ReactNode}) {
  const [preference,setPreference] = useState<ThemePreference>(() => {try {return parseTheme(localStorage.getItem(key));} catch {return 'system';}});
  useEffect(() => {const media=window.matchMedia('(prefers-color-scheme: dark)');
    const apply=()=>{document.documentElement.dataset.theme=resolveTheme(preference,media.matches);};
    apply(); media.addEventListener('change',apply);
    try {localStorage.setItem(key,preference);} catch { /* storage not available */ }
    return ()=>media.removeEventListener('change',apply);
  },[preference]);
  return <ThemeContext.Provider value={{preference,setPreference}}>{children}</ThemeContext.Provider>;
}
export function useTheme() {const context=useContext(ThemeContext); if(!context) throw new Error('Missing ThemeProvider'); return context;}
