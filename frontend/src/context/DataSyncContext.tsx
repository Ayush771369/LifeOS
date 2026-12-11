import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from 'react';

export type SyncDomain = 'tasks' | 'projects' | 'learning';

type DomainVersions = Record<SyncDomain, number>;

interface DataSyncContextValue {
  versions: DomainVersions;
  invalidate: (...domains: SyncDomain[]) => void;
}

const DataSyncContext = createContext<DataSyncContextValue | null>(null);

export function DataSyncProvider({ children }: { children: ReactNode }) {
  const [versions, setVersions] = useState<DomainVersions>({
    tasks: 0,
    projects: 0,
    learning: 0,
  });

  const invalidate = useCallback((...domains: SyncDomain[]) => {
    setVersions((prev) => {
      const next = { ...prev };
      for (const domain of domains) {
        next[domain] += 1;
      }
      return next;
    });
  }, []);

  const value = useMemo(() => ({ versions, invalidate }), [versions, invalidate]);
  return <DataSyncContext.Provider value={value}>{children}</DataSyncContext.Provider>;
}

export function useDataSync(): DataSyncContextValue {
  const ctx = useContext(DataSyncContext);
  if (!ctx) {
    throw new Error('useDataSync must be used inside DataSyncProvider');
  }
  return ctx;
}
