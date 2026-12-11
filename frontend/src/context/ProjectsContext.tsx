import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';

import { listProjects } from '../api/projects';
import type { Project } from '../api/types';
import { useDataSync } from './DataSyncContext';

interface ProjectsContextValue {
  projects: Project[];
  projectsById: Map<number, Project>;
  isLoading: boolean;
}

const ProjectsContext = createContext<ProjectsContextValue | null>(null);

export function ProjectsProvider({ children }: { children: ReactNode }) {
  const { versions } = useDataSync();
  const [projects, setProjects] = useState<Project[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const controller = new AbortController();
    setIsLoading(true);
    listProjects({ include_archived: true }, controller.signal)
      .then((items) => setProjects(items))
      .catch((err) => {
        if ((err as Error).name !== 'AbortError') {
          setProjects([]);
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setIsLoading(false);
        }
      });
    return () => controller.abort();
  }, [versions.projects]);

  const value = useMemo(() => {
    const projectsById = new Map<number, Project>();
    for (const project of projects) {
      projectsById.set(project.id, project);
    }
    return { projects, projectsById, isLoading };
  }, [projects, isLoading]);

  return <ProjectsContext.Provider value={value}>{children}</ProjectsContext.Provider>;
}

export function useProjectsLookup(): ProjectsContextValue {
  const ctx = useContext(ProjectsContext);
  if (!ctx) {
    throw new Error('useProjectsLookup must be used inside ProjectsProvider');
  }
  return ctx;
}
