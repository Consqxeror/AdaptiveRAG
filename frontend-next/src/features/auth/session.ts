import { useQuery } from '@tanstack/react-query';
import { ApiError, readApi } from '../../lib/api/client';
import { parseProfile } from '../../types/domain';
export function useSession() {
  return useQuery({queryKey: ['session'], staleTime: 0, gcTime: 0, refetchOnWindowFocus: 'always', refetchOnReconnect: 'always', refetchOnMount: 'always', queryFn: async ({signal}) => {
    try { return parseProfile(await readApi('/auth/me', signal)); }
    catch(error) { if(error instanceof ApiError && error.status === 401) return null; throw error; }
  }});
}
