import { useCallback, useEffect, useState } from 'react';

export const APP_ROUTES = ['dashboard', 'tasks', 'projects', 'learning'] as const;
export type AppRoute = (typeof APP_ROUTES)[number];

function parseRouteFromHash(hash: string): AppRoute {
  const cleaned = hash.replace(/^#\/?/, '').split('?')[0].toLowerCase();
  if ((APP_ROUTES as readonly string[]).includes(cleaned)) {
    return cleaned as AppRoute;
  }
  return 'dashboard';
}

export function useHashRoute(): {
  route: AppRoute;
  navigate: (target: AppRoute) => void;
} {
  const [route, setRoute] = useState<AppRoute>(() =>
    parseRouteFromHash(window.location.hash),
  );

  useEffect(() => {
    if (!window.location.hash || window.location.hash === '#' || window.location.hash === '#/') {
      window.location.replace('#/dashboard');
    }

    const onHashChange = () => {
      setRoute(parseRouteFromHash(window.location.hash));
    };

    window.addEventListener('hashchange', onHashChange);
    return () => window.removeEventListener('hashchange', onHashChange);
  }, []);

  const navigate = useCallback((target: AppRoute) => {
    const nextHash = `#/${target}`;
    if (window.location.hash !== nextHash) {
      window.location.hash = nextHash;
    } else {
      setRoute(target);
    }
  }, []);

  return { route, navigate };
}
